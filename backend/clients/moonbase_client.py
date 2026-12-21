import asyncio
import os
import re
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import quote
import httpx
from dotenv import load_dotenv

load_dotenv()

MOONBASE_ENDPOINT = os.getenv("MOONBASE_ENDPOINT", "#").rstrip("/")
# trials permission only, never a full access key
MOONBASE_API_KEY = os.getenv("MOONBASE_API_KEY", "#")
MOONBASE_PRODUCT_ID = os.getenv("MOONBASE_PRODUCT_ID", "#")

_MAX_RETRIES = 2
_MAX_ERROR_BODY = 512

class MoonbaseError(Exception):
    """ status is Moonbase's HTTP status, 0 when it couldn't be reached """

    def __init__(self, status: int, body: str):
        self.status = status
        self.body = body[:_MAX_ERROR_BODY]
        super().__init__(f"Moonbase status {status}: {self.body}")

@dataclass
class Trial:
    id: str
    status: str
    expires_at: datetime

def moonbase_platform(platform: str | None) -> str:
    """ maps the plugin's platform, e.g. "macOS 26.1 arm64", onto the values Moonbase accepts, anything else is a 400 there """
    value = (platform or "").strip().lower()
    if not value:
        return ""
    if any(word in value for word in ("mac", "darwin", "os x", "osx")):
        return "Mac"
    if "win" in value:
        return "Windows"
    if "linux" in value:
        return "Linux"
    if value == "universal":
        return "Universal"
    return "Unknown"

def parse_moonbase_time(value: str) -> datetime:
    """ Moonbase sends up to 7 decimals of a second, fromisoformat only takes 6 """
    value = re.sub(r"(\.\d{6})\d+", r"\1", value.strip()).replace("Z", "+00:00")
    return datetime.fromisoformat(value)

class MoonbaseClient:
    def __init__(self, endpoint: str, api_key: str, transport: httpx.AsyncBaseTransport | None = None,
                 backoff: float = 0.3, total_timeout: float = 20.0):
        self.endpoint = endpoint.rstrip("/")
        self.api_key = api_key
        self.transport = transport
        self.backoff = backoff
        self.total_timeout = total_timeout

    async def start_trial(self, product_id: str, device_name: str, device_signature: str,
                          app_version: str = "", platform: str = "") -> Trial:
        """ one trial per device and product, asking again for the same device returns the same trial """
        params = {}
        if app_version:
            params["appVersion"] = app_version
        if moonbase_platform(platform):
            params["platform"] = moonbase_platform(platform)
        res = await self._request(
            "POST", f"/api/trials/{quote(product_id, safe='')}/request",
            params=params, json={"deviceName": device_name, "deviceSignature": device_signature}
        )
        try:
            data = res.json()
            trial = Trial(id=data["id"], status=data["status"], expires_at=parse_moonbase_time(data["expiresAt"]))
        except (ValueError, KeyError, TypeError, AttributeError):
            raise MoonbaseError(200, "Malformed trial response, missing id, status or expiresAt")
        if not trial.id or not trial.status:
            raise MoonbaseError(200, "Malformed trial response, missing id, status or expiresAt")
        return trial

    async def get_trial_token(self, trial_id: str) -> str:
        """ the signed token the plugin stores and checks against the public key built into it """
        res = await self._request("GET", f"/api/trials/{quote(trial_id, safe='')}/token")
        token = res.text.strip()
        if not token:
            raise MoonbaseError(200, "Empty trial token")
        return token

    async def _request(self, method: str, path: str, params: dict | None = None, json: dict | None = None) -> httpx.Response:
        try:
            return await asyncio.wait_for(self._request_with_retries(method, path, params, json), self.total_timeout)
        except asyncio.TimeoutError:
            raise MoonbaseError(0, f"No answer within {self.total_timeout:g}s")

    async def _request_with_retries(self, method: str, path: str, params: dict | None, json: dict | None) -> httpx.Response:
        """ network errors and 5xx are retried twice, a 4xx means the Moonbase dashboard is set up wrong and is never retried """
        headers = {"Api-Key": self.api_key, "Accept": "application/json, application/jwt, text/plain"}
        last_error = MoonbaseError(0, "No request made")
        async with httpx.AsyncClient(base_url=self.endpoint, timeout=httpx.Timeout(15.0, connect=5.0), transport=self.transport) as client:
            for attempt in range(_MAX_RETRIES + 1):
                if attempt:
                    await asyncio.sleep(self.backoff * 2 ** (attempt - 1))
                try:
                    res = await client.request(method, path, params=params, json=json, headers=headers)
                except httpx.TransportError as exc:
                    last_error = MoonbaseError(0, f"{type(exc).__name__}: {exc}")
                    continue
                if res.is_success:
                    return res
                last_error = MoonbaseError(res.status_code, res.text)
                if res.status_code < 500:
                    raise last_error
        raise last_error

moonbase_client = MoonbaseClient(MOONBASE_ENDPOINT, MOONBASE_API_KEY)
