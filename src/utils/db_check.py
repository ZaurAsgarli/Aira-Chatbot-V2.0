from __future__ import annotations

import asyncio
import logging
import os

import asyncpg
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("db-check")


async def main() -> None:
    load_dotenv()
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        logger.error("DATABASE_URL is missing in .env")
        return

    conn: asyncpg.Connection | None = None
    try:
        # asyncpg accepts postgresql:// or postgres://, not SQLAlchemy driver suffixes.
        if db_url.startswith("postgresql+asyncpg://"):
            db_url = db_url.replace("postgresql+asyncpg://", "postgresql://", 1)
        elif db_url.startswith("postgresql+psycopg2://"):
            db_url = db_url.replace("postgresql+psycopg2://", "postgresql://", 1)

        conn = await asyncpg.connect(db_url)
        logger.info("Connected to PostgreSQL successfully.")

        vector_enabled = await conn.fetchval(
            "SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'vector')"
        )
        logger.info("vector extension active: %s", bool(vector_enabled))

        stats_rows = await conn.fetchval("SELECT COUNT(*) FROM system_stats")
        history_rows = await conn.fetchval("SELECT COUNT(*) FROM user_vector_history")

        logger.info("system_stats rows: %s", stats_rows)
        logger.info("user_vector_history rows: %s", history_rows)
        logger.info("DB CHECK PASSED ✅")
    except Exception as exc:
        logger.exception("DB CHECK FAILED ❌ | details: %s", exc)
    finally:
        if conn is not None:
            await conn.close()


if __name__ == "__main__":
    asyncio.run(main())

