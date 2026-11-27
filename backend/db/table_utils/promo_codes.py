import asyncpg
from typing import Any, Dict

async def get(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        rows = await pool.fetch(
            """
            SELECT pc.id, pc.code, pc.shop_item_id, pc.discount_percent, pc.max_uses, pc.uses,
                   pc.expires_at, pc.active, pc.created_at,
                   EXISTS (
                       SELECT 1 FROM orders o
                       WHERE o.promo_code_id = pc.id AND o.user_id = $3 AND o.status = 'paid'
                   ) AS used_by_user

            FROM promo_codes pc

            WHERE ($1::varchar IS NULL OR pc.code = UPPER(TRIM($1)))
                AND ($2::bigint IS NULL OR pc.id = $2)

            ORDER BY pc.created_at
            """,
            data.get("code"),
            data.get("id"),
            data.get("user_id")
        )
        return [dict(row) for row in rows]
    except Exception as exc:
        raise

async def insert(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        row = await pool.fetchrow(
            """
            INSERT INTO promo_codes (code, shop_item_id, discount_percent, max_uses, expires_at, active)

            VALUES (UPPER(TRIM($1)), $2, $3, $4, $5, $6)

            RETURNING id, code, shop_item_id, discount_percent, max_uses, uses, expires_at, active, created_at
            """,
            data.get("code"),
            data.get("shop_item_id"),
            data.get("discount_percent"),
            data.get("max_uses"),
            data.get("expires_at"),
            data.get("active", True)
        )
        if row is None:
            raise RuntimeError(f"Failed to insert promo code {data.get('code')}")
        return dict(row)
    except Exception as exc:
        raise

async def update(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        row = await pool.fetchrow(
            """
            UPDATE promo_codes SET
                shop_item_id = COALESCE($2, shop_item_id),
                discount_percent = COALESCE($3, discount_percent),
                max_uses = COALESCE($4, max_uses),
                expires_at = COALESCE($5, expires_at),
                active = COALESCE($6, active),
                uses = uses + COALESCE($7, 0)

            WHERE id = $1

            RETURNING id, code, shop_item_id, discount_percent, max_uses, uses, expires_at, active, created_at
            """,
            data.get("id"),
            data.get("shop_item_id"),
            data.get("discount_percent"),
            data.get("max_uses"),
            data.get("expires_at"),
            data.get("active"),
            data.get("add_uses")
        )
        if row is None:
            raise RuntimeError(f"Promo code {data.get('id')} not found")
        return dict(row)
    except Exception as exc:
        raise

async def delete(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        row = await pool.fetchrow(
            """
            DELETE FROM promo_codes

            WHERE id = $1

            RETURNING id, code
            """,
            data.get("id")
        )
        if row is None:
            raise RuntimeError(f"Promo code {data.get('id')} not found")
        return dict(row)
    except Exception as exc:
        raise
