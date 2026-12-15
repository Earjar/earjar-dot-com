import json
import asyncpg
from typing import Any, Dict

async def get(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        rows = await pool.fetch(
            """
            SELECT id, name, tagline, description, cover_url AS cover, specs, price_cents AS price, available, moonbase_url AS "moonbaseUrl"

            FROM shop_items

            WHERE $1::varchar IS NULL OR id = $1

            ORDER BY created_at, id
            """,
            data.get("id")
        )
        # asyncpg returns JSONB as a string unless a codec is registered
        return [
            {**dict(row), "specs": json.loads(row["specs"]) if isinstance(row["specs"], str) else row["specs"]}
            for row in rows
        ]
    except Exception as exc:
        raise

async def insert(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        row = await pool.fetchrow(
            """
            INSERT INTO shop_items (id, name, tagline, description, cover_url, specs, price_cents, available, moonbase_url)

            VALUES ($1, $2, $3, $4, $5, $6::jsonb, $7, $8, $9)

            RETURNING id
            """,
            data.get("id"),
            data.get("name"),
            data.get("tagline", ""),
            data.get("description", ""),
            data.get("cover"),
            json.dumps(data.get("specs", [])),
            data.get("price"),
            data.get("available", False),
            data.get("moonbaseUrl")
        )
        if row is None:
            raise RuntimeError(f"Failed to insert shop item {data.get('id')}")
        return dict(row)
    except Exception as exc:
        raise

async def update(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        row = await pool.fetchrow(
            """
            UPDATE shop_items SET
                name = COALESCE($2, name),
                tagline = COALESCE($3, tagline),
                description = COALESCE($4, description),
                cover_url = COALESCE($5, cover_url),
                specs = COALESCE($6::jsonb, specs),
                price_cents = COALESCE($7, price_cents),
                available = COALESCE($8, available),
                moonbase_url = COALESCE($9, moonbase_url),
                updated_at = NOW()

            WHERE id = $1

            RETURNING id
            """,
            data.get("id"),
            data.get("name"),
            data.get("tagline"),
            data.get("description"),
            data.get("cover"),
            json.dumps(data["specs"]) if "specs" in data else None,
            data.get("price"),
            data.get("available"),
            data.get("moonbaseUrl")
        )
        if row is None:
            raise RuntimeError(f"Shop item {data.get('id')} not found")
        return dict(row)
    except Exception as exc:
        raise

async def delete(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        row = await pool.fetchrow(
            """
            DELETE FROM shop_items

            WHERE id = $1

            RETURNING id
            """,
            data.get("id")
        )
        if row is None:
            raise RuntimeError(f"Shop item {data.get('id')} not found")
        return dict(row)
    except Exception as exc:
        raise