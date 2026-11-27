import hmac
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
from utils.auth_utils import require_user, bearer

load_dotenv()

SESSION_TTL_SECONDS = 60 * 60 * 24 * 30
CODE_TTL_SECONDS = 60 * 10
# wrong guesses allowed before the code is thrown away, a 6 digit code can't be brute forced in 5 tries
MAX_CODE_ATTEMPTS = 5

auth_route = APIRouter()

@auth_route.post("/code")
async def send_login_code(request: Request, payload: Dict[str, Any] = Body(...)):
    """ payload: { email } emails a 6 digit sign in code. Works for new and existing users """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    try:
        email = (payload.get("email") or "").strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            raise HTTPException(status_code=400, detail="Please enter a valid email address")

        # one code per minute per email, so the endpoint can't be used to spam someone's inbox
        if not await redis_client.set(f"login_cooldown:{email}", 1, ex=60, nx=True):
            raise HTTPException(status_code=429, detail="A code was just sent, please wait a minute before asking for another")

        code = f"{secrets.randbelow(1_000_000):06d}"
        await redis_client.set(f"login_code:{email}", code, ex=CODE_TTL_SECONDS)
        await redis_client.delete(f"login_attempts:{email}")

        try:
            await resend_client.send_email(
                email,
                f"Your Earjar sign in code is {code}",
                f"<p>Your Earjar sign in code is:</p><p style='font-size:24px;font-weight:bold;letter-spacing:4px'>{code}</p>"
                f"<p>It expires in 10 minutes. If you didn't ask for this, you can ignore this email.</p>"
            )
        except Exception as exc:
            # let them retry straight away, the code never reached them
            await redis_client.delete(f"login_cooldown:{email}", f"login_code:{email}")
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
    """ payload: { email, code } signs the user in, creating their account on first sign in """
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

        await redis_client.delete(f"login_code:{email}", f"login_attempts:{email}")

        is_new = not await users.get(db_pool, {"email": email})
        user = await users.insert(db_pool, {"email": email})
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
                "user": {"id": user["id"], "email": user["email"], "name": user["name"], "isAdmin": user["is_admin"]}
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
        "data": {"id": user["id"], "email": user["email"], "name": user["name"], "isAdmin": user["is_admin"]}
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
