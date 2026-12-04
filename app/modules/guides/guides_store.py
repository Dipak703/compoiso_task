import json
import logging
from pathlib import Path

from psycopg.types.json import Jsonb
from psycopg_pool import AsyncConnectionPool

from app.modules.guides.guides_schemas import Guide, GuideSummary

logger = logging.getLogger(__name__)

ROOT_DIR = Path(__file__).resolve().parents[3]
LIBRARY_DIR = ROOT_DIR / "data" / "guides"
GENERATED_DIR = ROOT_DIR / "data" / "generated"


def load_library() -> dict[str, Guide]:
    guides = {}
    for path in sorted(LIBRARY_DIR.glob("*.json")):
        try:
            guide = Guide.model_validate_json(path.read_text(encoding="utf-8"))
        except ValueError:
            logger.exception("Skipping invalid library guide %s", path.name)
            continue

        guides[guide.slug] = guide

    return guides


class FileGuideStore:
    name = "files"

    def __init__(self, directory: Path = GENERATED_DIR):
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)

    async def get(self, slug: str) -> Guide | None:
        path = self.directory / f"{slug}.json"
        if not path.exists():
            return None

        return Guide.model_validate_json(path.read_text(encoding="utf-8"))

    async def list_all(self) -> list[Guide]:
        guides = []
        for path in sorted(self.directory.glob("*.json")):
            guides.append(Guide.model_validate_json(path.read_text(encoding="utf-8")))

        return guides

    async def list_summaries(self) -> list[GuideSummary]:
        return [GuideSummary.from_guide(guide) for guide in await self.list_all()]

    async def save(self, guide: Guide) -> None:
        path = self.directory / f"{guide.slug}.json"
        path.write_text(guide.model_dump_json(indent=2), encoding="utf-8")


class PostgresGuideStore:
    name = "postgres"

    def __init__(self, pool: AsyncConnectionPool):
        self.pool = pool

    async def get(self, slug: str) -> Guide | None:
        async with self.pool.connection() as conn:
            cursor = await conn.execute("select guide from tbl_guides where slug = %s", (slug,))
            row = await cursor.fetchone()

        if row is None:
            return None

        return Guide.model_validate(row[0])

    async def list_all(self) -> list[Guide]:
        async with self.pool.connection() as conn:
            cursor = await conn.execute("select guide from tbl_guides order by updated_at desc")
            rows = await cursor.fetchall()

        return [Guide.model_validate(row[0]) for row in rows]

    async def list_summaries(self) -> list[GuideSummary]:
        """Only the fields the sidebar and cards need, so the list stays small over a far-away database."""
        async with self.pool.connection() as conn:
            cursor = await conn.execute(
                """
                select slug, app_name, difficulty, origin,
                    guide->>'category',
                    guide->'verdict'->>'one_line',
                    guide->'verdict'->>'hands_on_time',
                    guide->'verdict'->>'approval_wait',
                    coalesce((guide->'review'->>'reviewed')::boolean, false)
                from tbl_guides
                order by updated_at desc
                """
            )
            rows = await cursor.fetchall()

        return [
            GuideSummary(
                slug=row[0],
                app_name=row[1],
                difficulty=row[2],
                origin=row[3],
                category=row[4] or "",
                one_line=row[5] or "",
                hands_on_time=row[6] or "",
                approval_wait=row[7] or "",
                reviewed=row[8],
            )
            for row in rows
        ]

    async def save(self, guide: Guide) -> None:
        payload = json.loads(guide.model_dump_json())
        async with self.pool.connection() as conn:
            await conn.execute(
                """
                insert into tbl_guides (slug, app_name, difficulty, origin, guide)
                values (%s, %s, %s, %s, %s)
                on conflict (slug) do update set
                    app_name = excluded.app_name,
                    difficulty = excluded.difficulty,
                    origin = excluded.origin,
                    guide = excluded.guide,
                    updated_at = now()
                """,
                (guide.slug, guide.app_name, guide.verdict.difficulty, guide.meta.origin, Jsonb(payload)),
            )
