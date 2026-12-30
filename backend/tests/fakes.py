""" in memory stand-ins for the database and Moonbase, shaped like BetaKeyRepo and MoonbaseClient """
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from clients.moonbase_client import MoonbaseError, Trial
from utils.beta_key_utils import BetaKeyCodec

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)

def make_codec() -> BetaKeyCodec:
    return BetaKeyCodec(bytes([1]) * 32, bytes([2]) * 32)

class FakeLocked:
    def __init__(self, repo, key):
        self.repo = repo
        self.key = key

    async def device(self, signature):
        return next((d for d in self.repo.device_rows if d["beta_key_id"] == self.key["id"] and d["device_signature"] == signature), None)

    async def device_count(self):
        return len([d for d in self.repo.device_rows if d["beta_key_id"] == self.key["id"]])

    async def touch_device(self, device_id, now):
        next(d for d in self.repo.device_rows if d["id"] == device_id)["last_seen_at"] = now

    async def insert_device(self, data):
        row = {"id": len(self.repo.device_rows) + 1, "beta_key_id": self.key["id"], "created_at": NOW, "last_seen_at": NOW,
               **{k: data.get(k) or "" for k in ("device_name", "platform", "app_version", "plugin_format")},
               **{k: data[k] for k in ("device_signature", "moonbase_trial_id", "trial_expires_at")}}
        self.repo.device_rows.append(row)
        return row

    async def update_key(self, data):
        return await self.repo.update_key(self.key["id"], data)

class FakeRepo:
    def __init__(self):
        self.key_rows = []
        self.device_rows = []
        self.lock = asyncio.Lock()

    async def key_by_hash(self, key_hash):
        return next((dict(k) for k in self.key_rows if k["key_hash"] == key_hash), None)

    async def key_by_user(self, user_id):
        return next((dict(k) for k in self.key_rows if k["user_id"] == user_id), None)

    async def insert_key(self, data):
        existing = await self.key_by_user(data["user_id"])
        if existing:
            return existing, False
        row = {"id": len(self.key_rows) + 1, "status": "issued", "created_at": NOW, "activated_at": None,
               "expires_at": None, "revoked_at": None, **data}
        self.key_rows.append(row)
        return dict(row), True

    async def update_key(self, key_id, data):
        row = next(k for k in self.key_rows if k["id"] == key_id)
        if data.get("status"):
            row["status"] = data["status"]
        for field in ("activated_at", "expires_at", "revoked_at"):
            if row[field] is None and data.get(field) is not None:
                row[field] = data[field]
        return dict(row)

    async def devices(self, key_id):
        return [d for d in self.device_rows if d["beta_key_id"] == key_id]

    @asynccontextmanager
    async def locked(self, key_id):
        async with self.lock:
            yield FakeLocked(self, next((dict(k) for k in self.key_rows if k["id"] == key_id), None))

class FakeTrials:
    """ one trial per device like Moonbase; fail_with makes every call raise that MoonbaseError """

    def __init__(self, trial_days=30, status="Active"):
        self.trials = {}
        self.trial_days = trial_days
        self.status = status
        self.fail_with = None
        self.started = []

    async def start_trial(self, product_id, device_name, device_signature, app_version="", platform=""):
        if self.fail_with:
            raise self.fail_with
        self.started.append((product_id, device_signature, platform))
        if device_signature not in self.trials:
            self.trials[device_signature] = Trial(f"trial-{len(self.trials) + 1}", self.status, NOW + timedelta(days=self.trial_days))
        return self.trials[device_signature]

    async def get_trial_token(self, trial_id):
        if self.fail_with:
            raise self.fail_with
        return f"token-for-{trial_id}"
