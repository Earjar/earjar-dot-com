import asyncio
import json
import os
import re
import secrets
import traceback
import asyncpg
from datetime import datetime, timezone
from typing import Any, Dict
from fastapi import APIRouter, Body, Depends, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from dotenv import load_dotenv
from clients import resend_client
from clients.cloud_fare_client import upload_file, BUCKET_NAME, INSTALLERS_BUCKET_NAME
from db.table_utils import users, shop_items, promo_codes, orders, license_keys, system_log
from utils.auth_utils import require_admin
from utils.date_utils import localtime_to_aware
from utils.license_utils import generate_license_key

load_dotenv()

CLIENT_ORIGINS = json.loads(os.getenv("CLIENT_ORIGINS", "[]"))
FRONTEND_URL = CLIENT_ORIGINS[0]
DISCORD_INVITE_URL = os.getenv("DISCORD_INVITE_URL", "")

admin_route = APIRouter(dependencies=[Depends(require_admin)])

@admin_route.get("/users")
async def fetch_users(request: Request):
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        return JSONResponse({
            "success": True,
            "message": "Fetched users",
            "data": jsonable_encoder(await users.get(db_pool, {}))
        }, status_code=200)

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to fetch users",
            "data": []
        }, status_code=500)

@admin_route.put("/users/{user_id}")
async def update_user(request: Request, user_id: int, payload: Dict[str, Any] = Body(...)):
    """ payload: any of name, email, is_admin, the rest are left unchanged """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        changes = {k: v for k, v in payload.items() if k in ("name", "email", "is_admin")}
        if not changes:
            raise HTTPException(status_code=400, detail="Nothing to update")

        if "email" in changes:
            changes["email"] = (changes["email"] or "").strip().lower()
            if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", changes["email"]):
                raise HTTPException(status_code=400, detail="Please enter a valid email address")

        if "is_admin" in changes and not isinstance(changes["is_admin"], bool):
            raise HTTPException(status_code=400, detail="is_admin must be true or false")

        # stops an admin locking themselves out
        if user_id == request.state.user_id and changes.get("is_admin") is False:
            raise HTTPException(status_code=400, detail="You can't remove your own admin access")

        if not await users.get(db_pool, {"id": user_id}):
            raise HTTPException(status_code=404, detail="User not found")

        try:
            user = await users.update(db_pool, {**changes, "id": user_id})
        except asyncpg.UniqueViolationError:
            raise HTTPException(status_code=409, detail="Another user already has that email")

        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "admin.user.updated", "user_id": request.state.user_id,
            "entity_type": "user", "entity_id": user_id, "details": changes
        })
        return JSONResponse({
            "success": True,
            "message": "User updated",
            "data": jsonable_encoder(user)
        }, status_code=200)

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to update user",
            "data": []
        }, status_code=500)

@admin_route.delete("/users/{user_id}")
async def delete_user(request: Request, user_id: int):
    """ only for users who own nothing, deleting a user would also delete their orders and license keys """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        if user_id == request.state.user_id:
            raise HTTPException(status_code=400, detail="You can't delete your own account")

        if not await users.get(db_pool, {"id": user_id}):
            raise HTTPException(status_code=404, detail="User not found")

        owned_orders = await orders.get(db_pool, {"user_id": user_id})
        owned_keys = await license_keys.get(db_pool, {"user_id": user_id})
        if owned_orders or owned_keys:
            raise HTTPException(
                status_code=409,
                detail=f"This user has {len(owned_orders)} order(s) and {len(owned_keys)} license key(s), they can't be deleted"
            )

        user = await users.delete(db_pool, {"id": user_id})
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "admin.user.deleted", "user_id": request.state.user_id,
            "entity_type": "user", "entity_id": user_id, "details": {"email": user["email"]}
        })
        return JSONResponse({
            "success": True,
            "message": "User deleted",
            "data": jsonable_encoder(user)
        }, status_code=200)

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to delete user",
            "data": []
        }, status_code=500)


@admin_route.get("/stats")
async def fetch_stats(request: Request):
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        all_users = await users.get(db_pool, {})
        paid_orders = await orders.get(db_pool, {"status": "paid"})
        all_keys = await license_keys.get(db_pool, {})
        return JSONResponse({
            "success": True,
            "message": "Fetched stats",
            "data": {
                "users": len(all_users),
                "paid_orders": len(paid_orders),
                "free_orders": sum(1 for order in paid_orders if order["total_cents"] == 0),
                "revenue_cents": sum(order["total_cents"] for order in paid_orders),
                "license_keys": len(all_keys),
                "activated_license_keys": sum(1 for key in all_keys if key["redeemed_at"] is not None),
                "promo_code_uses": sum(1 for order in paid_orders if order["promo_code_id"] is not None)
            }
        }, status_code=200)

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to fetch stats",
            "data": []
        }, status_code=500)

@admin_route.post("/shop-items")
async def create_shop_item(request: Request, payload: Dict[str, Any] = Body(...)):
    """ payload: { id, name, tagline, description, specs, price (cents), available } """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        item = await shop_items.insert(db_pool, payload)
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "admin.shop_item.created", "user_id": request.state.user_id,
            "entity_type": "shop_item", "entity_id": item["id"], "details": payload
        })
        return JSONResponse({
            "success": True,
            "message": "Shop item created",
            "data": item
        }, status_code=200)

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to create shop item",
            "data": []
        }, status_code=500)

@admin_route.put("/shop-items/{shop_item_id}")
async def update_shop_item(request: Request, shop_item_id: str, payload: Dict[str, Any] = Body(...)):
    """ payload: any of the create fields, the rest are left unchanged. Set available to false to hide an item people already own """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        item = await shop_items.update(db_pool, {**payload, "id": shop_item_id})
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "admin.shop_item.updated", "user_id": request.state.user_id,
            "entity_type": "shop_item", "entity_id": shop_item_id, "details": payload
        })
        return JSONResponse({
            "success": True,
            "message": "Shop item updated",
            "data": item
        }, status_code=200)

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to update shop item",
            "data": []
        }, status_code=500)

@admin_route.delete("/shop-items/{shop_item_id}")
async def delete_shop_item(request: Request, shop_item_id: str):
    """ only for items nobody owns yet, items with license keys or orders have to be hidden instead so owners keep their downloads """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        if not await shop_items.get(db_pool, {"id": shop_item_id}):
            raise HTTPException(status_code=404, detail="Shop item not found")

        owners = [key for key in await license_keys.get(db_pool, {}) if key["shop_item_id"] == shop_item_id]
        if owners:
            raise HTTPException(status_code=409, detail=f"{len(owners)} license key(s) exist for this item, hide it instead of deleting it")

        try:
            item = await shop_items.delete(db_pool, {"id": shop_item_id})
        except asyncpg.ForeignKeyViolationError:
            # an order (e.g. one waiting on payment) still points at the item
            raise HTTPException(status_code=409, detail="This item is part of an order, hide it instead of deleting it")

        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "admin.shop_item.deleted", "user_id": request.state.user_id,
            "entity_type": "shop_item", "entity_id": shop_item_id
        })
        return JSONResponse({
            "success": True,
            "message": "Shop item deleted",
            "data": item
        }, status_code=200)

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to delete shop item",
            "data": []
        }, status_code=500)

@admin_route.post("/shop-items/{shop_item_id}/upload")
async def upload_shop_item_file(request: Request, shop_item_id: str, file: UploadFile, kind: str = "installer"):
    """ kind=installer stores the VST behind license checked downloads, kind=cover stores a public cover image """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        if kind not in ("installer", "cover"):
            raise HTTPException(status_code=400, detail="kind must be installer or cover")

        # installers go to the private bucket, covers to the public one served from the custom domain
        key = f"plugins/{shop_item_id}/{secrets.token_hex(8)}-{file.filename}" if kind == "installer" else f"covers/{shop_item_id}/{file.filename}"
        bucket = INSTALLERS_BUCKET_NAME if kind == "installer" else BUCKET_NAME
        public_url = await asyncio.to_thread(upload_file, await file.read(), key, file.content_type, bucket)
        await shop_items.update(db_pool, {"id": shop_item_id, "download_key": key} if kind == "installer" else {"id": shop_item_id, "cover": public_url})

        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": f"admin.shop_item.{kind}_uploaded", "user_id": request.state.user_id,
            "entity_type": "shop_item", "entity_id": shop_item_id, "details": {"key": key, "size": file.size}
        })
        return JSONResponse({
            "success": True,
            "message": f"{kind.capitalize()} uploaded",
            "data": {"key": key}
        }, status_code=200)

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to upload file",
            "data": []
        }, status_code=500)

@admin_route.get("/promo-codes")
async def fetch_promo_codes(request: Request):
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        return JSONResponse({
            "success": True,
            "message": "Fetched promo codes",
            "data": jsonable_encoder(await promo_codes.get(db_pool, {}))
        }, status_code=200)

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to fetch promo codes",
            "data": []
        }, status_code=500)

@admin_route.post("/promo-codes")
async def create_promo_codes(request: Request, payload: Dict[str, Any] = Body(...)):
    """
    payload: { code, discount_percent (1-100), shop_item_id?, max_uses?, expires_at? (ISO date) }
    or leave out code and send count to generate that many single use codes for invites
    """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        codes = [payload["code"]] if payload.get("code") else [f"EJ-{secrets.token_hex(4).upper()}" for _ in range(int(payload.get("count", 1)))]
        created = []
        for code in codes:
            created.append(await promo_codes.insert(db_pool, {
                **payload,
                "code": code,
                "max_uses": payload.get("max_uses", None if payload.get("code") else 1),
                "expires_at": localtime_to_aware(payload["expires_at"]) if payload.get("expires_at") else None
            }))
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "admin.promo_codes.created", "user_id": request.state.user_id,
            "entity_type": "promo_code", "details": {**payload, "codes": codes}
        })
        return JSONResponse({
            "success": True,
            "message": f"Created {len(created)} promo code(s)",
            "data": jsonable_encoder(created)
        }, status_code=200)

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to create promo codes",
            "data": []
        }, status_code=500)

@admin_route.put("/promo-codes/{promo_code_id}")
async def update_promo_code(request: Request, promo_code_id: int, payload: Dict[str, Any] = Body(...)):
    """ payload: any of discount_percent, shop_item_id, max_uses, expires_at, active. Set active to false to disable a code """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        promo = await promo_codes.update(db_pool, {
            **{k: v for k, v in payload.items() if k != "add_uses"},
            "id": promo_code_id,
            "expires_at": localtime_to_aware(payload["expires_at"]) if payload.get("expires_at") else None
        })
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "admin.promo_code.updated", "user_id": request.state.user_id,
            "entity_type": "promo_code", "entity_id": promo_code_id, "details": payload
        })
        return JSONResponse({
            "success": True,
            "message": "Promo code updated",
            "data": jsonable_encoder(promo)
        }, status_code=200)

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to update promo code",
            "data": []
        }, status_code=500)

@admin_route.get("/license-keys")
async def fetch_license_keys(request: Request):
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        keys = await license_keys.get(db_pool, {})
        return JSONResponse({
            "success": True,
            "message": "Fetched license keys",
            "data": jsonable_encoder([{k: v for k, v in key.items() if k != "download_key"} for key in keys])
        }, status_code=200)

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to fetch license keys",
            "data": []
        }, status_code=500)

@admin_route.post("/license-keys")
async def issue_license_key(request: Request, payload: Dict[str, Any] = Body(...)):
    """ payload: { email, shop_item_id } gives a plugin away without an order, the user is created if they don't exist yet """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        user = await users.insert(db_pool, {"email": payload["email"]})
        key = await license_keys.insert(db_pool, {
            "license_key": generate_license_key(), "user_id": user["id"], "shop_item_id": payload["shop_item_id"]
        })
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "admin.license.issued", "user_id": request.state.user_id,
            "entity_type": "license_key", "entity_id": key["id"],
            "details": {"to_user_id": user["id"], "shop_item_id": payload["shop_item_id"], "key_ending": key["license_key"][-4:]}
        })
        return JSONResponse({
            "success": True,
            "message": "License key issued",
            "data": jsonable_encoder(key)
        }, status_code=200)

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to issue license key",
            "data": []
        }, status_code=500)

@admin_route.put("/license-keys/{license_key}/revoke")
async def revoke_license_key(request: Request, license_key: str):
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        key = await license_keys.update(db_pool, {"license_key": license_key, "revoked_at": datetime.now(timezone.utc)})
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "admin.license.revoked", "user_id": request.state.user_id,
            "entity_type": "license_key", "entity_id": key["id"], "details": {"key_ending": key["license_key"][-4:]}
        })
        return JSONResponse({
            "success": True,
            "message": "License key revoked",
            "data": jsonable_encoder(key)
        }, status_code=200)

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to revoke license key",
            "data": []
        }, status_code=500)

@admin_route.post("/invites")
async def send_invites(request: Request, payload: Dict[str, Any] = Body(...)):
    """
    payload: { emails: [...], shop_item_id, discount_percent, poster_url? }
    each email gets its own single use promo code, a link to the shop and the discord invite
    """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        sent, failed = [], []
        for email in payload.get("emails", []):
            promo = await promo_codes.insert(db_pool, {
                "code": f"EJ-{secrets.token_hex(4).upper()}", "shop_item_id": payload.get("shop_item_id"),
                "discount_percent": payload.get("discount_percent", 100), "max_uses": 1
            })
            try:
                await resend_client.send_email(
                    email,
                    "You're invited to Earjar",
                    (f"<img src='{payload['poster_url']}' alt='' style='max-width:100%'/>" if payload.get("poster_url") else "")
                    + f"<p>Use the code <b>{promo['code']}</b> at checkout on <a href='{FRONTEND_URL}/shop'>earjar</a>.</p>"
                    + (f"<p>Join the community on <a href='{DISCORD_INVITE_URL}'>Discord</a>.</p>" if DISCORD_INVITE_URL else "")
                )
                sent.append(email)
            except Exception as exc:
                failed.append(email)
                await system_log.insert(db_pool, {
                    "request_id": request.state.request_id, "level": "error", "action": "email.failed", "user_id": request.state.user_id,
                    "entity_type": "promo_code", "entity_id": promo["id"], "details": {"type": "invite", "to": email, "error": str(exc)}
                })
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "admin.invites.sent", "user_id": request.state.user_id,
            "details": {"sent": sent, "failed": failed, "shop_item_id": payload.get("shop_item_id")}
        })
        return JSONResponse({
            "success": True,
            "message": f"Sent {len(sent)} invite(s), {len(failed)} failed",
            "data": {"sent": sent, "failed": failed}
        }, status_code=200)

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to send invites",
            "data": []
        }, status_code=500)

@admin_route.get("/logs")
async def fetch_logs(request: Request, action: str | None = None, user_id: int | None = None,
                     request_id: str | None = None, level: str | None = None, limit: int = 100):
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        logs = await system_log.get(db_pool, {
            "action": action, "user_id": user_id, "request_id": request_id, "level": level, "limit": min(limit, 1000)
        })
        return JSONResponse({
            "success": True,
            "message": "Fetched logs",
            "data": jsonable_encoder(logs)
        }, status_code=200)

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to fetch logs",
            "data": []
        }, status_code=500)
