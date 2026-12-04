import logging
from pathlib import Path

from psycopg_pool import AsyncConnectionPool

logger = logging.getLogger(__name__)

MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


async def open_pool(database_url: str) -> AsyncConnectionPool | None:
    """Open the pool and apply migrations. Returns None when the database is unreachable."""
    # Supabase poolers don't support server-side prepared statements across sessions
    pool = AsyncConnectionPool(
        database_url,
        open=False,
        min_size=1,
        max_size=5,
        kwargs={"prepare_threshold": None},
    )
    try:
        await pool.open(wait=True, timeout=10)
        await apply_migrations(pool)
    except Exception as exc:
        logger.warning("Database unavailable, falling back to file storage: %s", type(exc).__name__)
        await pool.close()

        return None

    return pool


async def apply_migrations(pool: AsyncConnectionPool) -> None:
    async with pool.connection() as conn:
        for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
            await conn.execute(path.read_text(encoding="utf-8"))
