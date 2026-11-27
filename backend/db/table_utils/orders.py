import asyncpg
from typing import Any, Dict

async def get(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        rows = await pool.fetch(
            """
            SELECT o.id, o.reference, o.user_id, o.promo_code_id, o.subtotal_cents, o.discount_cents,
                   o.total_cents, o.status, o.paid_at, o.created_at,
                   oi.shop_item_id, oi.price_cents AS item_price_cents, oi.discount_cents AS item_discount_cents

            FROM orders o

            LEFT JOIN order_items oi ON oi.order_id = o.id

            WHERE ($1::varchar IS NULL OR o.reference = $1)
                AND ($2::bigint IS NULL OR o.user_id = $2)
                AND ($3::varchar IS NULL OR o.status = $3)

            ORDER BY o.created_at, o.id
            """,
            data.get("reference"),
            data.get("user_id"),
            data.get("status")
        )
        # one row per order item, folded back into one dict per order with an items list
        orders: Dict[int, Dict[str, Any]] = {}
        for row in rows:
            order = orders.setdefault(row["id"], {
                **{k: v for k, v in dict(row).items() if not k.startswith("item_") and k != "shop_item_id"},
                "items": []
            })
            if row["shop_item_id"] is not None:
                order["items"].append({
                    "shop_item_id": row["shop_item_id"],
                    "price_cents": row["item_price_cents"],
                    "discount_cents": row["item_discount_cents"]
                })
        return list(orders.values())
    except Exception as exc:
        raise

async def insert(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        async with pool.acquire() as conn:
            async with conn.transaction():
                row = await conn.fetchrow(
                    """
                    INSERT INTO orders (reference, user_id, promo_code_id, subtotal_cents, discount_cents, total_cents)

                    VALUES ($1, $2, $3, $4, $5, $6)

                    RETURNING id, reference, user_id, promo_code_id, subtotal_cents, discount_cents, total_cents, status, created_at
                    """,
                    data.get("reference"),
                    data.get("user_id"),
                    data.get("promo_code_id"),
                    data.get("subtotal_cents"),
                    data.get("discount_cents", 0),
                    data.get("total_cents")
                )
                if row is None:
                    raise RuntimeError(f"Failed to insert order {data.get('reference')}")
                for item in data.get("items", []):
                    await conn.execute(
                        """
                        INSERT INTO order_items (order_id, shop_item_id, price_cents, discount_cents)

                        VALUES ($1, $2, $3, $4)
                        """,
                        row["id"],
                        item.get("shop_item_id"),
                        item.get("price_cents"),
                        item.get("discount_cents", 0)
                    )
        return {**dict(row), "items": data.get("items", [])}
    except Exception as exc:
        raise

async def update(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        row = await pool.fetchrow(
            """
            UPDATE orders SET
                status = COALESCE($2::varchar, status),
                paid_at = CASE WHEN $2::varchar = 'paid' THEN NOW() ELSE paid_at END

            WHERE id = $1 AND ($3::varchar IS NULL OR status = $3)

            RETURNING id, reference, user_id, promo_code_id, subtotal_cents, discount_cents, total_cents, status, paid_at, created_at
            """,
            data.get("id"),
            data.get("status"),
            data.get("from_status")
        )
        if row is None:
            raise RuntimeError(f"Order {data.get('id')} not found or not {data.get('from_status')}")
        return dict(row)
    except Exception as exc:
        raise

async def delete(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        row = await pool.fetchrow(
            """
            DELETE FROM orders

            WHERE id = $1

            RETURNING id, reference
            """,
            data.get("id")
        )
        if row is None:
            raise RuntimeError(f"Order {data.get('id')} not found")
        return dict(row)
    except Exception as exc:
        raise
