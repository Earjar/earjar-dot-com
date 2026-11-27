import hmac
import hashlib
import os
import httpx
from dotenv import load_dotenv

load_dotenv()

PAYSTACK_SECRET_KEY = os.getenv("PAYSTACK_SECRET_KEY", "#")

async def initialize_transaction(email: str, amount_cents: int, reference: str, callback_url: str, cancel_url: str) -> str:
    async with httpx.AsyncClient(timeout=15) as client:
        res = await client.post(
            "https://api.paystack.co/transaction/initialize",
            headers={"Authorization": f"Bearer {PAYSTACK_SECRET_KEY}"},
            json={
                "email": email,
                # paystack takes the amount in the currency's subunit, cents for ZAR
                "amount": amount_cents,
                "currency": "ZAR",
                "reference": reference,
                "callback_url": callback_url,
                "metadata": {"cancel_action": cancel_url}
            }
        )
    res.raise_for_status()
    return res.json()["data"]["authorization_url"]

def is_valid_signature(body: bytes, signature: str | None) -> bool:
    expected = hmac.new(PAYSTACK_SECRET_KEY.encode(), body, hashlib.sha512).hexdigest()
    return hmac.compare_digest(expected, signature or "")
