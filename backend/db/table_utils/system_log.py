import json
import asyncpg
from typing import Any, Dict

# append only: there is no update or delete so the log can't be rewritten

async def get(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        rows = await pool.fetch(
            """
            SELECT id, request_id, level, action, user_id, entity_type, entity_id, ip, user_agent, details, created_at

            FROM system_log

            WHERE ($1::varchar IS NULL OR action = $1)
                AND ($2::bigint IS NULL OR user_id = $2)
                AND ($3::varchar IS NULL OR request_id = $3)
                AND ($4::varchar IS NULL OR level = $4)

            ORDER BY id DESC

            LIMIT $5
            """,
            data.get("action"),
            data.get("user_id"),
            data.get("request_id"),
            data.get("level"),
            data.get("limit", 100)
        )
        # asyncpg returns JSONB as a string unless a codec is registered
        return [
            {**dict(row), "details": json.loads(row["details"]) if isinstance(row["details"], str) else row["details"]}
            for row in rows
        ]
    except Exception as exc:
        raise

async def insert(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        row = await pool.fetchrow(
            """
            INSERT INTO system_log (request_id, level, action, user_id, entity_type, entity_id, ip, user_agent, details)

            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9::jsonb)

            RETURNING id
            """,
            data.get("request_id"),
            data.get("level", "info"),
            data.get("action"),
            data.get("user_id"),
            data.get("entity_type"),
            None if data.get("entity_id") is None else str(data.get("entity_id")),
            data.get("ip"),
            data.get("user_agent"),
            json.dumps(data.get("details", {}), default=str)
        )
        if row is None:
            raise RuntimeError(f"Failed to insert system log {data.get('action')}")
        return dict(row)
    except Exception as exc:
        raise
