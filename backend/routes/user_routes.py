import json
import os
import secrets
import traceback
import asyncpg
from html import escape
from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from clients import resend_client
from db.table_utils import system_log, users
from utils.auth_utils import require_user, clean_profile

load_dotenv()

CLIENT_ORIGINS = json.loads(os.getenv("CLIENT_ORIGINS", "[]"))
FRONTEND_URL = CLIENT_ORIGINS[0]
DISCORD_INVITE_URL = os.getenv("DISCORD_INVITE_URL", "")
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "")
# keep in sync with OPERATING_SYSTEMS in frontend/src/constants/profile.ts
OPERATING_SYSTEMS = ["macOS", "Windows", "Linux", "Other"]

user_route = APIRouter()

@user_route.post("/beta-testing")
async def submit_application(
    request: Request,
    full_name: str = Form(...),
    tester_type: str = Form(...),
    daw: str = Form(...),
    operating_system: str = Form(...),
    heard_about: str = Form(""),
    product_to_test: str = Form(...),
    user: dict = Depends(require_user),
):
    db_pool: asyncpg.Pool = request.app.state.db_pool
    profile = clean_profile(full_name, tester_type, daw)
    operating_system = operating_system.strip()
    if operating_system not in OPERATING_SYSTEMS:
        raise HTTPException(status_code=400, detail="Please pick the operating system you use")
    email = user["email"]
    application = {
        "Full name": profile["name"],
        "Email": email,
        "Tester type": profile["tester_type"],
        "DAW": profile["daw"],
        "Operating system": operating_system,
        "Heard about us from": heard_about.strip()[:500],
        "Product to test": product_to_test,
    }
    rows = "".join(
        f"<tr><td style='padding:4px 12px 4px 0'><b>{label}</b></td><td style='padding:4px 0'>{escape(value)}</td></tr>"
        for label, value in application.items()
    )
    try:
        # edits made on the form are saved to their account
        await users.update(db_pool, {"id": user["id"], **profile, "operating_system": operating_system})
        await resend_client.send_email(
            ADMIN_EMAIL,
            f"New beta testing application: {profile['name']}",
            "<h2>New beta testing application</h2>"
            "<p>Someone applied to beta test through the form.</p>"
            f"<table>{rows}</table>"
        )
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "beta.application.sent", "user_id": getattr(request.state, "user_id", None),
            "details": {"email": email, "tester_type": profile["tester_type"], "daw": profile["daw"], "operating_system": operating_system, "product_to_test": product_to_test}
        })
        # the application already reached the admin, so a failed confirmation is logged but not reported as a failed submit
        try:
            await resend_client.send_email(
                email,
                "We received your Earjar beta testing application",
                f"<p>Hi {escape(profile['name'])},</p>"
                "<p>Thanks for applying to beta test with Earjar. We've received your application and will be in touch by email.</p>"
                "<p>Here's what you sent us:</p>"
                f"<table>{rows}</table>"
            )
        except Exception as exc:
            traceback.print_exc()
            await system_log.insert(db_pool, {
                "request_id": request.state.request_id, "level": "error", "action": "email.failed", "user_id": getattr(request.state, "user_id", None),
                "details": {"type": "beta_application_confirmation", "to": email, "error": str(exc)}
            })
        return JSONResponse({
            "success": True,
            "message": "Thanks for applying! We'll be in touch by email.",
            "data": []
        }, status_code=200)

    except Exception as exc:
        traceback.print_exc()
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "level": "error", "action": "email.failed", "user_id": getattr(request.state, "user_id", None),
            "details": {"type": "beta_application", "to": ADMIN_EMAIL, "from_applicant": email, "error": str(exc)}
        })
        return JSONResponse({
            "success": False,
            "message": "Failed to submit your application, please try again",
            "data": []
        }, status_code=500)