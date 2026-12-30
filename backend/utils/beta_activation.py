"""
Beta key activation for STOG, ported from the staging Go API (api/internal/activation/service.go).

A key unlocks a 30 day Moonbase trial on up to BETA_MAX_DEVICES_PER_KEY devices. The beta window
starts at the key's first activation. A device that was already activated always gets its own trial
back, even after the window closed, and Moonbase decides whether that trial still runs.
"""
import math
import os
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import asyncpg
from dotenv import load_dotenv
from clients.moonbase_client import MoonbaseClient, MoonbaseError
from classes.logger import CustomLogger
from db.table_utils import beta_keys, beta_devices
from utils import beta_key_utils
from utils.beta_key_utils import BetaKeyCodec

load_dotenv()

BETA_MAX_DEVICES_PER_KEY = int(os.getenv("BETA_MAX_DEVICES_PER_KEY", 2))
# keep equal to the trial length of the product in Moonbase
BETA_LENGTH_DAYS = int(os.getenv("BETA_LENGTH_DAYS", 30))

custom_logger = CustomLogger()

class ActivationError(Exception):
    """ an answer for the plugin, sent as { error: code, message } with the http status """

    def __init__(self, code: str, status: int, message: str):
        self.code = code
        self.status = status
        self.message = message
        super().__init__(f"{code} ({status}): {message}")

# the plugin shows these messages as they are, and has its own text per code as a fallback
def invalid_request(): return ActivationError("invalid_request", 400, "Something went wrong, please update STOG.")
def invalid_key(): return ActivationError("invalid_key", 404, "That key isn't valid. Check it on your dashboard.")
def device_limit_reached(max_devices: int): return ActivationError("device_limit_reached", 409, f"This key is already in use on {max_devices} devices.")
def key_expired(): return ActivationError("key_expired", 410, f"Your {BETA_LENGTH_DAYS}-day beta has ended.")
def key_revoked(): return ActivationError("key_revoked", 410, "This key has been disabled. Contact support.")
def rate_limited(): return ActivationError("rate_limited", 429, "Too many attempts, try again in a minute.")
def upstream_unavailable(): return ActivationError("upstream_unavailable", 502, "Activation server is busy, try again shortly.")

class LockedKey:
    """ a beta key held with SELECT ... FOR UPDATE until the transaction ends """

    def __init__(self, conn: asyncpg.Connection, key: dict | None):
        self.conn = conn
        self.key = key

    async def device(self, device_signature: str) -> dict | None:
        rows = await beta_devices.get(self.conn, {"beta_key_id": self.key["id"], "device_signature": device_signature})
        return rows[0] if rows else None

    async def device_count(self) -> int:
        return len(await beta_devices.get(self.conn, {"beta_key_id": self.key["id"]}))

    async def touch_device(self, device_id: int, now: datetime):
        await beta_devices.touch(self.conn, {"id": device_id, "last_seen_at": now})

    async def insert_device(self, data: dict) -> dict:
        return await beta_devices.insert(self.conn, {"beta_key_id": self.key["id"], **data})

    async def update_key(self, data: dict) -> dict:
        return await beta_keys.update(self.conn, {"id": self.key["id"], **data})

class BetaKeyRepo:
    """ the database side of activation, the tests swap it for an in memory one """

    def __init__(self, pool: asyncpg.Pool):
        self.pool = pool

    async def key_by_hash(self, key_hash: bytes) -> dict | None:
        rows = await beta_keys.get(self.pool, {"key_hash": key_hash})
        return rows[0] if rows else None

    async def key_by_user(self, user_id: int) -> dict | None:
        rows = await beta_keys.get(self.pool, {"user_id": user_id})
        return rows[0] if rows else None

    async def insert_key(self, data: dict) -> tuple[dict, bool]:
        return await beta_keys.insert(self.pool, data)

    async def update_key(self, key_id: int, data: dict) -> dict:
        return await beta_keys.update(self.pool, {"id": key_id, **data})

    async def devices(self, key_id: int) -> list[dict]:
        return await beta_devices.get(self.pool, {"beta_key_id": key_id})

    @asynccontextmanager
    async def locked(self, key_id: int):
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                yield LockedKey(conn, await beta_keys.lock(conn, {"id": key_id}))

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

def key_status(key: dict, now: datetime) -> str:
    """ revoked wins, then expired once the window has closed, else issued or active as stored """
    if key["status"] == "revoked":
        return "revoked"
    if key["expires_at"] is not None and now > key["expires_at"]:
        return "expired"
    return key["status"]

def days_left(expires_at: datetime | None, now: datetime) -> int | None:
    """ whole days rounded up, None until the first activation """
    if expires_at is None:
        return None
    return max(0, math.ceil((expires_at - now).total_seconds() / 86400))

def _upstream_error(op: str, last_four: str, exc: MoonbaseError) -> ActivationError:
    # a 4xx means Moonbase itself is set up wrong (trials off, wrong product id, key without trial rights)
    if 400 <= exc.status < 500:
        custom_logger.error(f"Moonbase rejected {op} for key ending {last_four}, check the Moonbase setup: {exc}")
    else:
        custom_logger.warning(f"Moonbase unavailable during {op} for key ending {last_four}: {exc}")
    return upstream_unavailable()

async def activate(repo: BetaKeyRepo, trials: MoonbaseClient, codec: BetaKeyCodec, request: dict,
                   product_id: str, now: datetime | None = None) -> dict:
    """ request: { key, deviceSignature, deviceName, platform, appVersion, pluginFormat } -> { token, expiresAt } """
    now = now or utc_now()
    body = beta_key_utils.normalize_beta_key(request.get("key"))
    if body is None:
        raise invalid_key()
    last_four = beta_key_utils.last4(body)
    key = await repo.key_by_hash(codec.hash(body))
    if key is None:
        raise invalid_key()
    if key["status"] == "revoked":
        raise key_revoked()

    signature = request["deviceSignature"]
    known = None
    trial = None
    async with repo.locked(key["id"]) as locked:
        key = locked.key
        # deleted between the lookup and the lock
        if key is None:
            raise invalid_key()
        if key["status"] == "revoked":
            raise key_revoked()

        known = await locked.device(signature)
        if known is not None:
            await locked.touch_device(known["id"], now)
        else:
            if key["expires_at"] is not None and now > key["expires_at"]:
                raise key_expired()
            if await locked.device_count() >= key["max_devices"]:
                raise device_limit_reached(key["max_devices"])
            # still under the lock so two new devices can't both take the last slot,
            # Moonbase returns the same trial if this device asks twice
            try:
                trial = await trials.start_trial(
                    product_id, request.get("deviceName") or "", signature,
                    app_version=request.get("appVersion") or "", platform=request.get("platform") or ""
                )
            except MoonbaseError as exc:
                raise _upstream_error("start trial", last_four, exc)
            if trial.status.lower() == "expired":
                custom_logger.info(f"Moonbase trial {trial.id} had already expired for key ending {last_four}")
                raise key_expired()
            await locked.insert_device({
                "device_signature": signature, "device_name": request.get("deviceName"),
                "moonbase_trial_id": trial.id, "trial_expires_at": trial.expires_at,
                "platform": request.get("platform"), "app_version": request.get("appVersion"),
                "plugin_format": request.get("pluginFormat")
            })
            if key["activated_at"] is None:
                await locked.update_key({
                    "status": "active", "activated_at": now, "expires_at": now + timedelta(days=BETA_LENGTH_DAYS)
                })

    trial_id, expires_at = (known["moonbase_trial_id"], known["trial_expires_at"]) if known else (trial.id, trial.expires_at)
    # outside the lock, if this fails after a new device was saved, the retry takes the known device path
    try:
        token = await trials.get_trial_token(trial_id)
    except MoonbaseError as exc:
        raise _upstream_error("get trial token", last_four, exc)
    if known is None:
        custom_logger.info(f"Device activated for key ending {last_four}, trial {trial_id}")
    return {"token": token, "expiresAt": expires_at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}

async def issue_key(repo: BetaKeyRepo, codec: BetaKeyCodec, user_id: int) -> tuple[dict, str, bool]:
    """ the user's key, made the first time; returns (row, formatted key, created) """
    for attempt in range(3):
        formatted = beta_key_utils.generate_beta_key()
        body = beta_key_utils.normalize_beta_key(formatted)
        try:
            key, created = await repo.insert_key({
                "user_id": user_id, "key_hash": codec.hash(body), "key_encrypted": codec.encrypt(body),
                "key_last4": beta_key_utils.last4(body), "max_devices": BETA_MAX_DEVICES_PER_KEY
            })
        except asyncpg.UniqueViolationError as exc:
            # two users drew the same key, 1 in 2^60, draw again
            if exc.constraint_name == "beta_keys_key_hash_key" and attempt < 2:
                continue
            raise
        if created:
            return key, formatted, True
        return key, beta_key_utils.format_beta_key(codec.decrypt(key["key_encrypted"])), False
    raise RuntimeError("Could not issue a beta key")

async def key_info(repo: BetaKeyRepo, codec: BetaKeyCodec, user_id: int, now: datetime | None = None) -> dict | None:
    """ what the dashboard shows, None when the user has no key yet """
    now = now or utc_now()
    key = await repo.key_by_user(user_id)
    if key is None:
        return None
    devices = await repo.devices(key["id"])
    return {
        "key": beta_key_utils.format_beta_key(codec.decrypt(key["key_encrypted"])),
        "status": key_status(key, now),
        "createdAt": key["created_at"],
        "activatedAt": key["activated_at"],
        "expiresAt": key["expires_at"],
        "daysLeft": days_left(key["expires_at"], now),
        "maxDevices": key["max_devices"],
        "devices": [{
            "deviceName": device["device_name"], "platform": device["platform"], "pluginFormat": device["plugin_format"],
            "createdAt": device["created_at"], "lastSeenAt": device["last_seen_at"]
        } for device in devices]
    }

async def revoke_key(repo: BetaKeyRepo, user_id: int, now: datetime | None = None) -> dict | None:
    """ stops new activations with the user's key, devices already activated keep their trial until Moonbase ends it """
    key = await repo.key_by_user(user_id)
    if key is None:
        return None
    return await repo.update_key(key["id"], {"status": "revoked", "revoked_at": now or utc_now()})
