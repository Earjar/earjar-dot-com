import asyncpg
from typing import Any, Dict

async def get(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        rows = await pool.fetch(
            """
            SELECT id, email, name, tester_type, daw, operating_system, google_id, is_admin, last_login_at, created_at, beta_status, beta_applied_at

            FROM users

            WHERE ($1::varchar IS NULL OR email = LOWER(TRIM($1)))
                AND ($2::bigint IS NULL OR id = $2)
                AND ($3::varchar IS NULL OR google_id = $3)
                AND ($4::varchar IS NULL OR beta_status = $4)

            ORDER BY created_at
            """,
            data.get("email"),
            data.get("id"),
            data.get("google_id"),
            data.get("beta_status")
        )
        return [dict(row) for row in rows]
    except Exception as exc:
        raise

async def insert(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        row = await pool.fetchrow(
            """
            INSERT INTO users (email, name, google_id, tester_type, daw)

            VALUES (LOWER(TRIM($1)), $2, $3, $4, $5)

            ON CONFLICT (email) DO UPDATE SET
                name = COALESCE(users.name, EXCLUDED.name),
                google_id = COALESCE(users.google_id, EXCLUDED.google_id),
                tester_type = COALESCE(users.tester_type, EXCLUDED.tester_type),
                daw = COALESCE(users.daw, EXCLUDED.daw)

            RETURNING id, email, name, tester_type, daw, operating_system, google_id, is_admin, last_login_at, created_at, beta_status, beta_applied_at
            """,
            data.get("email"),
            data.get("name"),
            data.get("google_id"),
            data.get("tester_type"),
            data.get("daw")
        )
        if row is None:
            raise RuntimeError(f"Failed to insert user {data.get('email')}")
        return dict(row)
    except Exception as exc:
        raise

async def update(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        row = await pool.fetchrow(
            """
            UPDATE users SET
                email = COALESCE(LOWER(TRIM($2)), email),
                name = COALESCE($3, name),
                google_id = COALESCE($4, google_id),
                is_admin = COALESCE($5, is_admin),
                last_login_at = COALESCE($6, last_login_at),
                tester_type = COALESCE($7, tester_type),
                daw = COALESCE($8, daw),
                operating_system = COALESCE($9, operating_system),
                beta_status = COALESCE($10, beta_status),
                beta_applied_at = COALESCE($11, beta_applied_at)

            WHERE id = $1

            RETURNING id, email, name, tester_type, daw, operating_system, google_id, is_admin, last_login_at, created_at, beta_status, beta_applied_at
            """,
            data.get("id"),
            data.get("email"),
            data.get("name"),
            data.get("google_id"),
            data.get("is_admin"),
            data.get("last_login_at"),
            data.get("tester_type"),
            data.get("daw"),
            data.get("operating_system"),
            data.get("beta_status"),
            data.get("beta_applied_at")
        )
        if row is None:
            raise RuntimeError(f"User {data.get('id')} not found")
        return dict(row)
    except Exception as exc:
        raise

async def delete(pool: asyncpg.Pool, data: Dict[str, Any]):
    try:
        row = await pool.fetchrow(
            """
            DELETE FROM users

            WHERE id = $1

            RETURNING id, email
            """,
            data.get("id")
        )
        if row is None:
            raise RuntimeError(f"User {data.get('id')} not found")
        return dict(row)
    except Exception as exc:
        raise
