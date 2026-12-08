import hmac
import json
import re
import secrets
import traceback
import asyncpg
from datetime import datetime, timezone
from typing import Any, Dict
from fastapi import APIRouter, Body, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from db.table_utils import users, system_log
from clients import resend_client
from clients.redis_client import redis_client
from utils.auth_utils import require_user, bearer, clean_profile, public_user

load_dotenv()

SESSION_TTL_SECONDS = 60 * 60 * 24 * 30
CODE_TTL_SECONDS = 60 * 10
MAX_CODE_ATTEMPTS = 5

auth_route = APIRouter()

@auth_route.post("/code")
async def send_login_code(request: Request, payload: Dict[str, Any] = Body(...)):
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        email = (payload.get("email") or "").strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            raise HTTPException(status_code=400, detail="Please enter a valid email address")

        # "login" needs an existing account, "register" needs a new email plus the profile details
        register = payload.get("mode") == "register"
        exists = bool(await users.get(db_pool, {"email": email}))
        if register and exists:
            raise HTTPException(status_code=409, detail="An account with that email already exists, please log in")
        if not register and not exists:
            raise HTTPException(status_code=404, detail="No account found for that email, please create one")
        profile = clean_profile(payload.get("name"), payload.get("tester_type"), payload.get("daw")) if register else None

        if not await redis_client.set(f"login_cooldown:{email}", 1, ex=60, nx=True):
            raise HTTPException(status_code=429, detail="A code was just sent, please wait a minute before asking for another")

        code = f"{secrets.randbelow(1_000_000):06d}"
        await redis_client.set(f"login_code:{email}", code, ex=CODE_TTL_SECONDS)
        await redis_client.delete(f"login_attempts:{email}")
        # held until the code is verified, the account is only created then
        if profile:
            await redis_client.set(f"register:{email}", json.dumps(profile), ex=CODE_TTL_SECONDS)

        try:
            await resend_client.send_email(
                email,
                f"Your Earjar sign in code is {code}",
                f"<p>Your Earjar sign in code is:</p><p style='font-size:24px;font-weight:bold;letter-spacing:4px'>{code}</p>"
                f"<p>It expires in 10 minutes. If you didn't ask for this, you can ignore this email.</p>"
            )
        except Exception as exc:
            # let them retry straight away, the code never reached them
            await redis_client.delete(f"login_cooldown:{email}", f"login_code:{email}", f"register:{email}")
            await system_log.insert(db_pool, {
                "request_id": request.state.request_id, "level": "error", "action": "email.failed",
                "entity_type": "email", "entity_id": email, "details": {"type": "login_code", "error": str(exc)}
            })
            raise
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "auth.code_sent",
            "entity_type": "email", "entity_id": email
        })
        return JSONResponse({
            "success": True,
            "message": "Code sent, check your email",
            "data": []
        }, status_code=200)

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Could not send the code, please try again",
            "data": []
        }, status_code=500)

@auth_route.post("/verify")
async def verify_login_code(request: Request, payload: Dict[str, Any] = Body(...)):
    """ payload: { email, code } signs the user in, creating their account if they registered with /code """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        email = (payload.get("email") or "").strip().lower()
        code = (payload.get("code") or "").strip()

        expected = await redis_client.get(f"login_code:{email}")
        if expected is None or not hmac.compare_digest(expected, code):
            attempts = await redis_client.incr(f"login_attempts:{email}")
            await redis_client.expire(f"login_attempts:{email}", CODE_TTL_SECONDS)
            if attempts >= MAX_CODE_ATTEMPTS:
                await redis_client.delete(f"login_code:{email}")
            await system_log.insert(db_pool, {
                "request_id": request.state.request_id, "level": "warning", "action": "user.login_failed",
                "entity_type": "email", "entity_id": email, "details": {"method": "email_code", "attempts": attempts}
            })
            raise HTTPException(
                status_code=401,
                detail="Too many wrong codes, please ask for a new one" if attempts >= MAX_CODE_ATTEMPTS else "That code is wrong or has expired"
            )

        rows = await users.get(db_pool, {"email": email})
        pending = None if rows else await redis_client.get(f"register:{email}")
        await redis_client.delete(f"login_code:{email}", f"login_attempts:{email}", f"register:{email}")
        if not rows and pending is None:
            raise HTTPException(status_code=404, detail="No account found for that email, please create one")

        is_new = not rows
        user = rows[0] if rows else await users.insert(db_pool, {"email": email, **json.loads(pending)})
        user = await users.update(db_pool, {"id": user["id"], "last_login_at": datetime.now(timezone.utc)})

        token = secrets.token_urlsafe(32)
        await redis_client.set(f"session:{token}", user["id"], ex=SESSION_TTL_SECONDS)

        request.state.user_id = user["id"]
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "user.signup" if is_new else "user.login",
            "user_id": user["id"], "entity_type": "user", "entity_id": user["id"], "details": {"method": "email_code"}
        })

        return JSONResponse({
            "success": True,
            "message": "Signed in",
            "data": {
                "token": token,
                "user": public_user(user)
            }
        }, status_code=200)

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to sign in",
            "data": []
        }, status_code=500)

@auth_route.get("/me")
async def get_me(user: dict = Depends(require_user)):
    return JSONResponse({
        "success": True,
        "message": "Fetched user",
        "data": public_user(user)
    }, status_code=200)

@auth_route.post("/logout")
async def logout(request: Request, user: dict = Depends(require_user), credentials = Depends(bearer)):
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        await redis_client.delete(f"session:{credentials.credentials}")
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "user.logout",
            "user_id": user["id"], "entity_type": "user", "entity_id": user["id"]
        })
        return JSONResponse({
            "success": True,
            "message": "Signed out",
            "data": []
        }, status_code=200)

    except Exception:
        traceback.print_exc()
        return JSONResponse({
            "success": False,
            "message": "Failed to sign out",
            "data": []
        }, status_code=500)
