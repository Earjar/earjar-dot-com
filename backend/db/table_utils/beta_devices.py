import asyncpg
from typing import Any, Dict

# pool can also be a connection inside a transaction
_COLUMNS = ("id, beta_key_id, device_signature, device_name, moonbase_trial_id, trial_expires_at, "
            "platform, app_version, plugin_format, created_at, last_seen_at")

async def get(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        rows = await pool.fetch(
            f"""
            SELECT {_COLUMNS}

            FROM beta_devices

            WHERE beta_key_id = $1
                AND ($2::varchar IS NULL OR device_signature = $2)

            ORDER BY created_at, id
            """,
            data.get("beta_key_id"),
            data.get("device_signature")
        )
        return [dict(row) for row in rows]
    except Exception as exc:
        raise

async def insert(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        row = await pool.fetchrow(
            f"""
            INSERT INTO beta_devices (beta_key_id, device_signature, device_name, moonbase_trial_id, trial_expires_at,
                                      platform, app_version, plugin_format)

            VALUES ($1, $2, $3, $4, $5, $6, $7, $8)

            RETURNING {_COLUMNS}
            """,
            data.get("beta_key_id"),
            data.get("device_signature"),
            data.get("device_name") or "",
            data.get("moonbase_trial_id"),
            data.get("trial_expires_at"),
            data.get("platform") or "",
            data.get("app_version") or "",
            data.get("plugin_format") or ""
        )
        if row is None:
            raise RuntimeError("Failed to insert beta device")
        return dict(row)
    except Exception as exc:
        raise

async def touch(pool: asyncpg.Pool, data: Dict[str, Any]):
    """ last_seen_at, each time a known device activates again """
    try:
        await pool.execute("UPDATE beta_devices SET last_seen_at = $2 WHERE id = $1", data.get("id"), data.get("last_seen_at"))
    except Exception as exc:
        raise
