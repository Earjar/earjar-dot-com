import asyncio
import base64
import html
import json
import os
import re
import traceback
import asyncpg
from html import escape
from typing import Any, Dict
from fastapi import APIRouter, Body, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from dotenv import load_dotenv
from clients import resend_client
from clients.cloud_fare_client import upload_file, BUCKET_NAME
from db.table_utils import users, shop_items, system_log
from utils import beta_activation, beta_key_utils
from utils.auth_utils import require_admin

load_dotenv()

# the invite image is embedded in every email, Resend allows 40MB per email after base64
INVITE_IMAGE_MAX_BYTES = 5 * 1024 * 1024
INVITE_IMAGE_CID = "invite-image"

CLIENT_ORIGINS = json.loads(os.getenv("CLIENT_ORIGINS", "[]"))
FRONTEND_URL = CLIENT_ORIGINS[0]
STOG_DOWNLOAD_MAC_URL = os.getenv("STOG_DOWNLOAD_MAC_URL", "")
STOG_DOWNLOAD_WIN_URL = os.getenv("STOG_DOWNLOAD_WIN_URL", "")
BETA_STATUSES = ["pending", "approved", "rejected"]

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


@admin_route.get("/beta-applications")
async def fetch_beta_applications(request: Request, status: str | None = None):
    """ everyone who sent the beta form, filtered by ?status=pending|approved|rejected; keys show only their last 4 """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        if status is not None and status not in BETA_STATUSES:
            raise HTTPException(status_code=400, detail="status must be pending, approved or rejected")
        repo = beta_activation.BetaKeyRepo(db_pool)
        now = beta_activation.utc_now()
        applicants = []
        for user in await users.get(db_pool, {"beta_status": status}):
            if not user["beta_status"]:
                continue
            key = await repo.key_by_user(user["id"])
            applicants.append({
                "id": user["id"], "email": user["email"], "name": user["name"], "testerType": user["tester_type"],
                "daw": user["daw"], "operatingSystem": user["operating_system"],
                "betaStatus": user["beta_status"], "appliedAt": user["beta_applied_at"],
                "key": {"last4": key["key_last4"], "status": beta_activation.key_status(key, now),
                        "expiresAt": key["expires_at"]} if key else None
            })
        return JSONResponse({
            "success": True,
            "message": "Fetched beta applications",
            "data": jsonable_encoder(applicants)
        }, status_code=200)

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to fetch beta applications",
            "data": []
        }, status_code=500)

def _beta_key_email(name: str | None, key: str) -> str:
    downloads = "".join(
        f"<li><a href='{url}'>Download STOG for {label}</a></li>"
        for label, url in (("macOS", STOG_DOWNLOAD_MAC_URL), ("Windows", STOG_DOWNLOAD_WIN_URL)) if url
    )
    return (
        f"<p>Hi {escape(name or 'there')},</p>"
        "<p>You're in! Here's your STOG beta key:</p>"
        f"<p style='font-size:20px;font-weight:bold;letter-spacing:2px'>{escape(key)}</p>"
        + (f"<ul>{downloads}</ul>" if downloads else "")
        + "<ol><li>Install STOG.</li><li>Open STOG in your DAW or as the standalone app.</li>"
        f"<li>Paste your key and press Activate.</li></ol>"
        f"<p>The beta runs for {beta_activation.BETA_LENGTH_DAYS} days from your first activation, "
        f"on up to {beta_activation.BETA_MAX_DEVICES_PER_KEY} devices. Your key is also on <a href='{FRONTEND_URL}/beta'>your beta dashboard</a>.</p>"
    )

@admin_route.put("/beta-applications/{user_id}/approve")
async def approve_beta_application(request: Request, user_id: int):
    """ issues the user's beta key and emails it; approving again sends the same key again """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        rows = await users.get(db_pool, {"id": user_id})
        if not rows or not rows[0]["beta_status"]:
            raise HTTPException(status_code=404, detail="This user hasn't applied to the beta")
        key, formatted, created = await beta_activation.issue_key(beta_activation.BetaKeyRepo(db_pool), beta_key_utils.get_codec(), user_id)
        user = await users.update(db_pool, {"id": user_id, "beta_status": "approved"})
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "admin.beta.approved", "user_id": request.state.user_id,
            "entity_type": "beta_key", "entity_id": key["id"],
            "details": {"to_user_id": user_id, "key_ending": key["key_last4"], "created": created}
        })
        try:
            await resend_client.send_email(user["email"], "Your STOG beta key", _beta_key_email(user["name"], formatted))
            emailed = True
        except Exception as exc:
            # the key is issued either way and shows on their dashboard, approving again resends it
            emailed = False
            await system_log.insert(db_pool, {
                "request_id": request.state.request_id, "level": "error", "action": "email.failed", "user_id": request.state.user_id,
                "entity_type": "beta_key", "entity_id": key["id"], "details": {"type": "beta_key", "to": user["email"], "error": str(exc)}
            })
        return JSONResponse({
            "success": True,
            "message": "Approved and emailed the beta key" if emailed else "Approved, but the email failed, approve again to resend it",
            "data": {"userId": user_id, "keyLast4": key["key_last4"], "emailed": emailed}
        }, status_code=200)

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to approve the beta application",
            "data": []
        }, status_code=500)

@admin_route.put("/beta-applications/{user_id}/reject")
async def reject_beta_application(request: Request, user_id: int):
    """ sends nothing; a key they already had is revoked so it can't activate new devices """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        rows = await users.get(db_pool, {"id": user_id})
        if not rows or not rows[0]["beta_status"]:
            raise HTTPException(status_code=404, detail="This user hasn't applied to the beta")
        await users.update(db_pool, {"id": user_id, "beta_status": "rejected"})
        key = await beta_activation.revoke_key(beta_activation.BetaKeyRepo(db_pool), user_id)
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "admin.beta.rejected", "user_id": request.state.user_id,
            "entity_type": "user", "entity_id": user_id, "details": {"key_revoked": key is not None}
        })
        return JSONResponse({
            "success": True,
            "message": "Rejected the beta application" + (" and revoked their key" if key else ""),
            "data": {"userId": user_id, "keyRevoked": key is not None}
        }, status_code=200)

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to reject the beta application",
            "data": []
        }, status_code=500)
