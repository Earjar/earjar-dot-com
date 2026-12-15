import asyncio
import base64
import html
import json
import re
import traceback
import asyncpg
from typing import Any, Dict
from fastapi import APIRouter, Body, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from clients import resend_client
from clients.cloud_fare_client import upload_file, BUCKET_NAME
from db.table_utils import users, shop_items, system_log
from utils.auth_utils import require_admin

# the invite image is embedded in every email, Resend allows 40MB per email after base64
INVITE_IMAGE_MAX_BYTES = 5 * 1024 * 1024
INVITE_IMAGE_CID = "invite-image"

admin_route = APIRouter(dependencies=[Depends(require_admin)])

def check_moonbase_url(payload: Dict[str, Any]) -> None:
    """ checkout sends buyers straight to this link, so only a full https link is accepted """
    url = payload.get("moonbaseUrl")
    if url is not None and not re.fullmatch(r"https://\S+", str(url)):
        raise HTTPException(status_code=400, detail="The Moonbase link must be a full https:// link")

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
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        if user_id == request.state.user_id:
            raise HTTPException(status_code=400, detail="You can't delete your own account")

        if not await users.get(db_pool, {"id": user_id}):
            raise HTTPException(status_code=404, detail="User not found")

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
        return JSONResponse({
            "success": True,
            "message": "Fetched stats",
            "data": {
                "users": len(all_users)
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
    """ payload: { id, name, tagline, description, specs, price (cents), available, moonbaseUrl } """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        check_moonbase_url(payload)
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

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to create shop item",
            "data": []
        }, status_code=500)

@admin_route.put("/shop-items/{shop_item_id}")
async def update_shop_item(request: Request, shop_item_id: str, payload: Dict[str, Any] = Body(...)):
    """ payload: any of the create fields, the rest are left unchanged. Set available to false to hide an item """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        check_moonbase_url(payload)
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

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to update shop item",
            "data": []
        }, status_code=500)

@admin_route.delete("/shop-items/{shop_item_id}")
async def delete_shop_item(request: Request, shop_item_id: str):
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        if not await shop_items.get(db_pool, {"id": shop_item_id}):
            raise HTTPException(status_code=404, detail="Shop item not found")

        item = await shop_items.delete(db_pool, {"id": shop_item_id})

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
async def upload_shop_item_file(request: Request, shop_item_id: str, file: UploadFile):
    """ stores a public cover image, the installer itself is hosted on Moonbase """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        # covers go to the public bucket served from the custom domain
        key = f"covers/{shop_item_id}/{file.filename}"
        public_url = await asyncio.to_thread(upload_file, await file.read(), key, file.content_type, BUCKET_NAME)
        await shop_items.update(db_pool, {"id": shop_item_id, "cover": public_url})

        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "admin.shop_item.cover_uploaded", "user_id": request.state.user_id,
            "entity_type": "shop_item", "entity_id": shop_item_id, "details": {"key": key, "size": file.size}
        })
        return JSONResponse({
            "success": True,
            "message": "Cover uploaded",
            "data": {"key": key}
        }, status_code=200)

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to upload file",
            "data": []
        }, status_code=500)

@admin_route.post("/invites")
async def send_invites(
    request: Request,
    emails: str = Form(...),
    subject: str = Form(...),
    body: str = Form(...),
    links: str = Form("[]"),
    image: UploadFile | None = File(None)
):
    """
    multipart form: emails (JSON list), subject, body (plain text, blank lines start a new paragraph),
    links (JSON list of { label, url }), image (optional file, shown inline at the top)
    """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        try:
            email_list = [str(email).strip() for email in json.loads(emails) if "@" in str(email)]
            link_list = [{"label": str(link["label"]).strip(), "url": str(link["url"]).strip()} for link in json.loads(links)]
        except (ValueError, TypeError, KeyError):
            raise HTTPException(status_code=400, detail="Emails and links must be valid lists")
        if not email_list:
            raise HTTPException(status_code=400, detail="Add at least one email address")
        if not subject.strip() or not body.strip():
            raise HTTPException(status_code=400, detail="Subject and body are required")
        if any(not link["label"] or not re.fullmatch(r"https?://\S+", link["url"]) for link in link_list):
            raise HTTPException(status_code=400, detail="Every link needs text and a full http(s):// URL")

        attachments = None
        if image is not None and image.filename:
            if not (image.content_type or "").startswith("image/"):
                raise HTTPException(status_code=400, detail="The image must be an image file")
            content = await image.read()
            if len(content) > INVITE_IMAGE_MAX_BYTES:
                raise HTTPException(status_code=400, detail="The image must be 5MB or smaller")
            attachments = [{"filename": image.filename, "content": base64.b64encode(content).decode(), "content_id": INVITE_IMAGE_CID}]

        # everything typed is escaped, so it shows as written and can't break the email
        paragraphs = [part.strip() for part in re.split(r"\n\s*\n", body.strip()) if part.strip()]
        email_html = (
            (f"<img src='cid:{INVITE_IMAGE_CID}' alt='' style='max-width:100%'/>" if attachments else "")
            + "".join(f"<p>{html.escape(part).replace(chr(10), '<br/>')}</p>" for part in paragraphs)
            + "".join(f"<p><a href='{html.escape(link['url'], quote=True)}'>{html.escape(link['label'])}</a></p>" for link in link_list)
        )

        sent, failed = [], []
        for email in email_list:
            try:
                await resend_client.send_email(email, subject.strip(), email_html, attachments)
                sent.append(email)
            except Exception as exc:
                failed.append(email)
                await system_log.insert(db_pool, {
                    "request_id": request.state.request_id, "level": "error", "action": "email.failed", "user_id": request.state.user_id,
                    "entity_type": "invite", "entity_id": email, "details": {"type": "invite", "to": email, "error": str(exc)}
                })
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "admin.invites.sent", "user_id": request.state.user_id,
            "details": {"sent": sent, "failed": failed, "subject": subject.strip()}
        })
        return JSONResponse({
            "success": True,
            "message": f"Sent {len(sent)} invite(s), {len(failed)} failed",
            "data": {"sent": sent, "failed": failed}
        }, status_code=200)

    except HTTPException:
        raise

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
