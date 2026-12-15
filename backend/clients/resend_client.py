import os
import httpx
from dotenv import load_dotenv

load_dotenv()

RESEND_API_KEY = os.getenv("RESEND_API_KEY", "#")
# must be on a domain verified in Resend, e.g. "Earjar <noreply@earjar.com>"
RESEND_FROM = os.getenv("RESEND_FROM", "#")

async def send_email(to: str, subject: str, html: str, attachments: list[dict] | None = None):
    """ attachments: [{ filename, content (base64), content_id? }], an attachment with a content_id is shown inline via <img src="cid:..."> """
    body = {"from": RESEND_FROM, "to": [to], "subject": subject, "html": html}
    if attachments:
        body["attachments"] = attachments
    async with httpx.AsyncClient(timeout=15) as client:
        res = await client.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {RESEND_API_KEY}"},
            json=body
        )
    res.raise_for_status()
