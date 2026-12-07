import json
import os
import secrets
import traceback
import asyncpg
from html import escape
from fastapi import APIRouter, Form, Request
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from clients import resend_client
from db.table_utils import system_log

load_dotenv()

CLIENT_ORIGINS = json.loads(os.getenv("CLIENT_ORIGINS", "[]"))
FRONTEND_URL = CLIENT_ORIGINS[0]
DISCORD_INVITE_URL = os.getenv("DISCORD_INVITE_URL", "")
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "")

user_route = APIRouter()

@user_route.post("/beta-testing")
async def submit_application(
    request: Request,
    full_name: str = Form(...),
    email: str = Form(...),
    tester_type: str = Form(...),
    product_to_test: str = Form(...),
):
    db_pool: asyncpg.Pool = request.app.state.db_pool
    application = {
        "Full name": full_name,
        "Email": email,
        "Tester type": tester_type,
        "Product to test": product_to_test,
    }
    rows = "".join(
        f"<tr><td style='padding:4px 12px 4px 0'><b>{label}</b></td><td style='padding:4px 0'>{escape(value)}</td></tr>"
        for label, value in application.items()
    )
    try:
        await resend_client.send_email(
            ADMIN_EMAIL,
            f"New beta testing application: {full_name}",
            "<h2>New beta testing application</h2>"
            "<p>Someone applied to beta test through the form on the home page.</p>"
            f"<table>{rows}</table>"
        )
        await system_log.insert(db_pool, {
            "request_id": request.state.request_id, "action": "beta.application.sent", "user_id": getattr(request.state, "user_id", None),
            "details": {"email": email, "tester_type": tester_type, "product_to_test": product_to_test}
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