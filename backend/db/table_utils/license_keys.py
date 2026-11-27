import asyncpg
from typing import Any, Dict

async def get(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        rows = await pool.fetch(
            """
            SELECT lk.id, lk.license_key, lk.user_id, u.email, lk.shop_item_id, si.name AS shop_item_name,
                   si.download_key, lk.order_id, lk.redeemed_at, lk.revoked_at, lk.created_at

            FROM license_keys lk

            JOIN users u ON u.id = lk.user_id

            JOIN shop_items si ON si.id = lk.shop_item_id

            WHERE ($1::varchar IS NULL OR lk.license_key = UPPER(TRIM($1)))
                AND ($2::bigint IS NULL OR lk.user_id = $2)
                AND ($3::bigint IS NULL OR lk.order_id = $3)

            ORDER BY lk.created_at
            """,
            data.get("license_key"),
            data.get("user_id"),
            data.get("order_id")
        )
        return [dict(row) for row in rows]
    except Exception as exc:
        raise

async def insert(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        row = await pool.fetchrow(
            """
            INSERT INTO license_keys (license_key, user_id, shop_item_id, order_id)

            VALUES (UPPER(TRIM($1)), $2, $3, $4)

            ON CONFLICT (user_id, shop_item_id) DO UPDATE SET license_key = license_keys.license_key

            RETURNING id, license_key, user_id, shop_item_id, order_id, redeemed_at, revoked_at, created_at
            """,
            data.get("license_key"),
            data.get("user_id"),
            data.get("shop_item_id"),
            data.get("order_id")
        )
        if row is None:
            raise RuntimeError("Failed to insert license key")
        return dict(row)
    except Exception as exc:
        raise

async def update(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        row = await pool.fetchrow(
            """
            UPDATE license_keys SET
                redeemed_at = COALESCE(redeemed_at, $2),
                revoked_at = COALESCE(revoked_at, $3)

            WHERE license_key = UPPER(TRIM($1))

            RETURNING id, license_key, user_id, shop_item_id, order_id, redeemed_at, revoked_at, created_at
            """,
            data.get("license_key"),
            data.get("redeemed_at"),
            data.get("revoked_at")
        )
        if row is None:
            raise RuntimeError("License key not found")
        return dict(row)
    except Exception as exc:
        raise

async def delete(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        row = await pool.fetchrow(
            """
            DELETE FROM license_keys

            WHERE license_key = UPPER(TRIM($1))

            RETURNING id, license_key
            """,
            data.get("license_key")
        )
        if row is None:
            raise RuntimeError("License key not found")
        return dict(row)
    except Exception as exc:
        raise
