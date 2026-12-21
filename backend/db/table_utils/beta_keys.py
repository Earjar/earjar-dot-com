import asyncpg
from typing import Any, Dict

# pool can also be a connection inside a transaction, e.g. for lock()
_COLUMNS = "id, user_id, key_hash, key_encrypted, key_last4, status, max_devices, created_at, activated_at, expires_at, revoked_at"

async def get(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        rows = await pool.fetch(
            f"""
            SELECT {_COLUMNS}

            FROM beta_keys

            WHERE ($1::bigint IS NULL OR user_id = $1)
                AND ($2::bytea IS NULL OR key_hash = $2)

            ORDER BY created_at
            """,
            data.get("user_id"),
            data.get("key_hash")
        )
        return [dict(row) for row in rows]
    except Exception as exc:
        raise

async def insert(pool: asyncpg.Pool, data: Dict[str, Any]):
    """ returns (key, created), a user who already has a key gets theirs back instead of a second one """
    try:
        row = await pool.fetchrow(
            f"""
            INSERT INTO beta_keys (user_id, key_hash, key_encrypted, key_last4, max_devices)

            VALUES ($1, $2, $3, $4, $5)

            ON CONFLICT (user_id) DO NOTHING

            RETURNING {_COLUMNS}
            """,
            data.get("user_id"),
            data.get("key_hash"),
            data.get("key_encrypted"),
            data.get("key_last4"),
            data.get("max_devices")
        )
        if row is not None:
            return dict(row), True
        existing = await get(pool, {"user_id": data.get("user_id")})
        if not existing:
            raise RuntimeError(f"Failed to insert beta key for user {data.get('user_id')}")
        return existing[0], False
    except Exception as exc:
        raise

async def lock(conn: asyncpg.Connection, data: Dict[str, Any]):
    """ only inside a transaction, holds the key until it ends so two new devices can't both take the last slot """
    try:
        row = await conn.fetchrow(f"SELECT {_COLUMNS} FROM beta_keys WHERE id = $1 FOR UPDATE", data.get("id"))
        return dict(row) if row else None
    except Exception as exc:
        raise

async def update(pool: asyncpg.Pool, data: Dict[str, Any]):
    """ activated_at and expires_at are only set once, by the first activation """
    try:
        row = await pool.fetchrow(
            f"""
            UPDATE beta_keys SET
                status = COALESCE($2, status),
                activated_at = COALESCE(activated_at, $3),
                expires_at = COALESCE(expires_at, $4),
                revoked_at = COALESCE(revoked_at, $5)

            WHERE id = $1

            RETURNING {_COLUMNS}
            """,
            data.get("id"),
            data.get("status"),
            data.get("activated_at"),
            data.get("expires_at"),
            data.get("revoked_at")
        )
        if row is None:
            raise RuntimeError(f"Beta key {data.get('id')} not found")
        return dict(row)
    except Exception as exc:
        raise
