import json
import os
import secrets
import traceback
import asyncpg
from datetime import datetime, timezone
from typing import Any, Dict
from fastapi import APIRouter, Body, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from classes.logger import CustomLogger
from clients import paystack_client, resend_client
from db.table_utils import shop_items, promo_codes, orders, license_keys, system_log
from utils.auth_utils import require_user
from utils.license_utils import generate_license_key

load_dotenv()

CLIENT_ORIGINS = json.loads(os.getenv("CLIENT_ORIGINS", "[]"))
# links in emails and payment redirects go to the first origin, so list the live site first in production
FRONTEND_URL = CLIENT_ORIGINS[0]
DISCORD_INVITE_URL = os.getenv("DISCORD_INVITE_URL", "")

custom_logger = CustomLogger()
payment_route = APIRouter()

async def price_order(db_pool: asyncpg.Pool, user_id: int, item_ids: list[str], code: str | None) -> Dict[str, Any]:
    """ prices always come from the database, never from the frontend. Raises a 400 for anything that can't be bought """
    if not item_ids:
        raise HTTPException(status_code=400, detail="Your cart is empty")

    catalog = {item["id"]: item for item in await shop_items.get(db_pool, {})}
    owned = {key["shop_item_id"] for key in await license_keys.get(db_pool, {"user_id": user_id})}
    for item_id in item_ids:
        item = catalog.get(item_id)
        if item is None or not item["available"] or item["price"] is None:
            raise HTTPException(status_code=400, detail=f"{item['name'] if item else item_id} isn't available right now")
        if item_id in owned:
            raise HTTPException(status_code=400, detail=f"You already own {item['name']}")

    promo = None
    if code:
        rows = await promo_codes.get(db_pool, {"code": code, "user_id": user_id})
        promo = rows[0] if rows else None
        if (
            promo is None or not promo["active"]
            or (promo["expires_at"] and promo["expires_at"] < datetime.now(timezone.utc))
            or (promo["max_uses"] is not None and promo["uses"] >= promo["max_uses"])
        ):
            raise HTTPException(status_code=400, detail="That promo code isn't valid")
        if promo["used_by_user"]:
            raise HTTPException(status_code=400, detail="You've already used that promo code")
        if promo["shop_item_id"] and promo["shop_item_id"] not in item_ids:
            raise HTTPException(status_code=400, detail="That promo code doesn't apply to anything in your cart")

    items = []
    for item_id in dict.fromkeys(item_ids):
        price = catalog[item_id]["price"]
        applies = promo is not None and promo["shop_item_id"] in (None, item_id)
        if not applies:
            discount_cents = 0
        else:
            discount_cents = price * promo["discount_percent"]
            
        items.append({
            "shop_item_id": item_id,
            "price_cents": price,
            "discount_cents": discount_cents
        })

    subtotal = sum(item["price_cents"] for item in items)
    discount = sum(item["discount_cents"] for item in items)
    return {"items": items, "promo": promo, "subtotal_cents": subtotal, "discount_cents": discount, "total_cents": subtotal - discount}

async def fulfill_order(request: Request, db_pool: asyncpg.Pool, order: Dict[str, Any]):
    """ marks the order paid and issues a license key per item. Safe to call twice, e.g. when paystack retries a webhook """
    if order["status"] == "paid":
        return

    # from_status makes this fail if another request already marked it paid
    await orders.update(db_pool, {"id": order["id"], "status": "paid", "from_status": "pending"})
    if order["promo_code_id"]:
        await promo_codes.update(db_pool, {"id": order["promo_code_id"], "add_uses": 1})

    for item in order["items"]:
        await license_keys.insert(db_pool, {
            "license_key": generate_license_key(), "user_id": order["user_id"],
            "shop_item_id": item["shop_item_id"], "order_id": order["id"]
        })
    keys = await license_keys.get(db_pool, {"order_id": order["id"]})

    await system_log.insert(db_pool, {
        "request_id": request.state.request_id, "action": "order.paid", "user_id": order["user_id"],
        "entity_type": "order", "entity_id": order["reference"],
        "details": {"total_cents": order["total_cents"], "promo_code_id": order["promo_code_id"]}
    })
    for key in keys:
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "license.issued", "user_id": order["user_id"],
            "entity_type": "license_key", "entity_id": key["id"],
            # only the last 4 characters, the full key is a secret
            "details": {"shop_item_id": key["shop_item_id"], "key_ending": key["license_key"][-4:]}
        })

    # the order is already paid, so a failed email is logged instead of failing the request
    try:
        rows = "".join(f"<li><b>{key['shop_item_name']}</b>: <code>{key['license_key']}</code></li>" for key in keys)
        await resend_client.send_email(
            keys[0]["email"],
            f"Your Earjar order {order['reference']}",
            f"<p>Thanks for your order! Here are your license keys:</p><ul>{rows}</ul>"
            f"<p>Download your plugins here: <a href='{FRONTEND_URL}/checkout/success?order={order['reference']}'>your downloads</a></p>"
            + (f"<p>Join the community on <a href='{DISCORD_INVITE_URL}'>Discord</a>.</p>" if DISCORD_INVITE_URL else "")
        )
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "email.sent", "user_id": order["user_id"],
            "entity_type": "order", "entity_id": order["reference"], "details": {"type": "order_confirmation"}
        })
    except Exception as exc:
        custom_logger.exception(f"Failed to send order email for {order['reference']}")
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "level": "error", "action": "email.failed", "user_id": order["user_id"],
            "entity_type": "order", "entity_id": order["reference"], "details": {"error": str(exc)}
        })

@payment_route.post("/promo")
async def apply_promo(request: Request, payload: Dict[str, Any] = Body(...), user: dict = Depends(require_user)):
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        try:
            priced = await price_order(db_pool, user["id"], payload.get("items", []), payload.get("code"))
        except HTTPException as exc:
            await system_log.insert(db_pool, {
                "request_id": request.state.request_id, "level": "warning", "action": "promo.rejected", "user_id": user["id"],
                "entity_type": "promo_code", "entity_id": payload.get("code"), "details": {"reason": exc.detail}
            })
            raise

        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "promo.applied", "user_id": user["id"],
            "entity_type": "promo_code", "entity_id": priced["promo"]["id"], "details": {"discount_cents": priced["discount_cents"]}
        })
        return JSONResponse({
            "success": True,
            "message": "Promo code applied",
            "data": {
                "code": priced["promo"]["code"],
                "discountPercent": priced["promo"]["discount_percent"],
                "discount": priced["discount_cents"],
                "total": priced["total_cents"]
            }
        }, status_code=200)

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to apply promo code",
            "data": []
        }, status_code=500)

@payment_route.post("/checkout")
async def create_checkout(request: Request, payload: Dict[str, Any] = Body(...), user: dict = Depends(require_user)):
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        priced = await price_order(db_pool, user["id"], payload.get("items", []), payload.get("promoCode"))
        order = await orders.insert(db_pool, {
            "reference": f"EJ-{secrets.token_hex(6).upper()}",
            "user_id": user["id"],
            "promo_code_id": priced["promo"]["id"] if priced["promo"] else None,
            "subtotal_cents": priced["subtotal_cents"],
            "discount_cents": priced["discount_cents"],
            "total_cents": priced["total_cents"],
            "items": priced["items"]
        })
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "order.created", "user_id": user["id"],
            "entity_type": "order", "entity_id": order["reference"],
            "details": {"items": [item["shop_item_id"] for item in priced["items"]], "total_cents": order["total_cents"]}
        })

        success_url = f"{FRONTEND_URL}/checkout/success?order={order['reference']}"
        if order["total_cents"] == 0:
            # fully discounted, nothing to charge so skip the payment provider
            await fulfill_order(request, db_pool, order)
            checkout_url = success_url
        else:
            checkout_url = await paystack_client.initialize_transaction(
                user["email"], order["total_cents"], order["reference"], success_url, f"{FRONTEND_URL}/checkout/cancelled"
            )

        return JSONResponse({
            "success": True,
            "message": "Checkout started",
            "data": {"orderId": order["reference"], "checkoutUrl": checkout_url}
        }, status_code=200)

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Could not start checkout, please try again",
            "data": []
        }, status_code=500)

@payment_route.post("/webhook")
async def paystack_webhook(request: Request):
    """ set this as the webhook URL in the paystack dashboard: <backend>/payment/webhook """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        body = await request.body()
        if not paystack_client.is_valid_signature(body, request.headers.get("x-paystack-signature")):
            await system_log.insert(db_pool, {
                "request_id": request.state.request_id, "level": "warning", "action": "webhook.invalid_signature"
            })
            raise HTTPException(status_code=401, detail="Invalid signature")

        event = json.loads(body)
        data = event.get("data", {})
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "webhook.received", "entity_type": "order",
            "entity_id": data.get("reference"), "details": {"event": event.get("event"), "status": data.get("status")}
        })

        if event.get("event") == "charge.success":
            rows = await orders.get(db_pool, {"reference": data.get("reference")})
            order = rows[0] if rows else None
            if order and data.get("amount") == order["total_cents"] and data.get("currency") == "ZAR":
                request.state.user_id = order["user_id"]
                await fulfill_order(request, db_pool, order)
            else:
                await system_log.insert(db_pool, {
                    "request_id": request.state.request_id, "level": "error", "action": "webhook.mismatch",
                    "entity_type": "order", "entity_id": data.get("reference"),
                    "details": {"amount": data.get("amount"), "currency": data.get("currency")}
                })

        return JSONResponse({
            "success": True,
            "message": "Webhook received",
            "data": []
        }, status_code=200)

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to process webhook",
            "data": []
        }, status_code=500)

@payment_route.get("/orders/{reference}")
async def fetch_order(request: Request, reference: str, user: dict = Depends(require_user)):
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        rows = await orders.get(db_pool, {"reference": reference, "user_id": user["id"]})
        if not rows:
            raise HTTPException(status_code=404, detail="Order not found")

        order = rows[0]
        keys = await license_keys.get(db_pool, {"order_id": order["id"]}) if order["status"] == "paid" else []
        return JSONResponse({
            "success": True,
            "message": "Fetched order",
            "data": {
                "orderId": order["reference"],
                "status": order["status"],
                "total": order["total_cents"],
                "licenses": [
                    {"shopItemId": key["shop_item_id"], "name": key["shop_item_name"], "licenseKey": key["license_key"]}
                    for key in keys
                ],
                "discordUrl": DISCORD_INVITE_URL
            }
        }, status_code=200)

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to fetch order",
            "data": []
        }, status_code=500)
