from pathlib import Path
import asyncpg

QUERIES_DIR = Path(__file__).resolve().parent.parent / "queries"

# order matters, tables are created after the tables they reference
TABLE_SCRIPTS = ["system_log.sql", "shop_items.sql", "users.sql", "promo_codes.sql", "orders.sql", "license_keys.sql"]

async def create_tables(pool: asyncpg.Pool) -> None:
    """Create the shop tables if they are missing and seed shop_items. Safe to run on every startup."""
    async with pool.acquire() as conn:
        for script in TABLE_SCRIPTS:
            sql = (QUERIES_DIR / script).read_text(encoding="utf-8")
            # strip comments and run one statement at a time, TiDB's PostgreSQL layer may not take multi-statement strings
            sql = "\n".join(line for line in sql.splitlines() if not line.strip().startswith("--"))
            for stmt in sql.split(";"):
                if stmt.strip():
                    await conn.execute(stmt)
