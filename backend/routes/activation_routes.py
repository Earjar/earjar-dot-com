import asyncio
import json
import traceback
import asyncpg
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from classes.logger import CustomLogger
from clients.moonbase_client import moonbase_client, MOONBASE_PRODUCT_ID
from clients.redis_client import redis_client
from db.table_utils import system_log
from utils import beta_activation, beta_key_utils
from utils.beta_activation import ActivationError

custom_logger = CustomLogger()
activation_route = APIRouter()

# The plugin calls this route, not the website. It reads a flat { token, expiresAt } or { error, message },
# so unlike the other routes there's no { success, message, data } wrapper. Keep the shape as it is,
# installed copies of STOG can't be changed.
MAX_BODY_BYTES = 8 * 1024
MAX_SIGNATURE_LENGTH = 512
MAX_FIELD_LENGTH = 128
# under the plugin's own 40s wait, and the Vercel function's maxDuration has to be above it
ACTIVATE_TIMEOUT_SECONDS = 25
IP_LIMIT, IP_WINDOW_SECONDS = 10, 60
KEY_LIMIT, KEY_WINDOW_SECONDS = 20, 60 * 60

def _error(exc: ActivationError, retry_after: int | None = None) -> JSONResponse:
    headers = {"Retry-After": str(retry_after)} if retry_after else None
    return JSONResponse({"error": exc.code, "message": exc.message}, status_code=exc.status, headers=headers)

def _valid(body) -> bool:
    if not isinstance(body, dict):
        return False
    fields = ["key", "deviceSignature", "deviceName", "platform", "appVersion", "pluginFormat"]
    if any(not isinstance(body.get(field, ""), str) for field in fields):
        return False
    if any(not body.get(field, "").strip() for field in ["key", "deviceSignature", "deviceName"]):
        return False
    if len(body["deviceSignature"]) > MAX_SIGNATURE_LENGTH:
        return False
    return all(len(body.get(field, "")) <= MAX_FIELD_LENGTH for field in fields if field != "deviceSignature")

async def _log(db_pool: asyncpg.Pool, row: dict):
    """ never lets a failed log write turn a finished activation into an error """
    try:
        await system_log.insert(db_pool, row)
    except Exception:
        custom_logger.exception("Failed to write activation to system_log")

async def _over_limit(bucket: str, limit: int, window: int) -> int | None:
    """ seconds to wait when the bucket is full, else None; a fixed window per bucket in redis """
    try:
        count = await redis_client.incr(bucket)
        if count == 1:
            await redis_client.expire(bucket, window)
        if count <= limit:
            return None
        return max(int(await redis_client.ttl(bucket)), 1)
    except Exception:
        # an activation is worth more than the limit, so a redis outage lets it through
        custom_logger.exception(f"Rate limit check failed for {bucket.split(':')[1]} bucket")
        return None

@activation_route.post("/activate")
async def activate(request: Request):
    """ payload: { key, deviceSignature, deviceName, platform, appVersion, pluginFormat } from STOG """
    db_pool: asyncpg.Pool = request.app.state.db_pool
    ip = request.headers.get("x-forwarded-for", "").split(",")[0].strip() or (request.client.host if request.client else "unknown")
    wait = await _over_limit(f"activate:ip:{ip}", IP_LIMIT, IP_WINDOW_SECONDS)
    if wait:
        return _error(beta_activation.rate_limited(), wait)

    raw = await request.body()
    try:
        body = json.loads(raw) if len(raw) <= MAX_BODY_BYTES else None
    except ValueError:
        body = None
    if not _valid(body):
        return _error(beta_activation.invalid_request())

    key_body = beta_key_utils.normalize_beta_key(body["key"])
    last_four = beta_key_utils.last4(key_body) if key_body else ""
    try:
        codec = beta_key_utils.get_codec()
        if key_body:
            wait = await _over_limit(f"activate:key:{codec.hash(key_body).hex()}", KEY_LIMIT, KEY_WINDOW_SECONDS)
            if wait:
                return _error(beta_activation.rate_limited(), wait)

        result = await asyncio.wait_for(
            beta_activation.activate(beta_activation.BetaKeyRepo(db_pool), moonbase_client, codec, body, MOONBASE_PRODUCT_ID),
            ACTIVATE_TIMEOUT_SECONDS
        )
        await _log(db_pool, {
            "request_id": request.state.request_id, "action": "beta.activated", "entity_type": "beta_key",
            "details": {"key_ending": last_four, "plugin_format": body.get("pluginFormat"), "platform": body.get("platform")}
        })
        return JSONResponse(result, status_code=200)

    except (ActivationError, asyncio.TimeoutError) as exc:
        # a timeout while waiting on the key lock or the database gets the same answer as a slow Moonbase
        error = exc if isinstance(exc, ActivationError) else beta_activation.upstream_unavailable()
        await _log(db_pool, {
            "request_id": request.state.request_id, "level": "warning", "action": "beta.activation_failed",
            "entity_type": "beta_key", "details": {"key_ending": last_four, "error": error.code}
        })
        return _error(error)

    except Exception:
        traceback.print_exc()
        return JSONResponse({"error": "internal_error", "message": "Internal error."}, status_code=500)
