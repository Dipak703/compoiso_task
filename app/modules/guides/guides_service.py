import time
from functools import lru_cache

import markdown
from markupsafe import Markup

from app.constants.guide_constants import DIFFICULTY_ORDER
from app.core.http.api_error import ApiError
from app.core.templates import templates
from app.helpers.url_helper import normalize_url
from app.modules.guides.guides_schemas import Backed, Guide, GuideSummary
from app.modules.guides.guides_store import ROOT_DIR, FileGuideStore, PostgresGuideStore, load_library

START_GUIDE_PATH = ROOT_DIR / "docs" / "START_HERE.md"
LIVE_BASE_URL = "https://147-93-27-222.sslip.io"

SUMMARY_CACHE_SECONDS = 60
GUIDE_CACHE_SECONDS = 300


class GuideState:
    def __init__(self):
        self.library: dict[str, Guide] = {}
        self.store: FileGuideStore | PostgresGuideStore = FileGuideStore()
        self.summary_cache: tuple[float, list[GuideSummary]] | None = None
        self.guide_cache: dict[str, tuple[float, Guide]] = {}


state = GuideState()


def init_guides(store: FileGuideStore | PostgresGuideStore) -> None:
    state.library = load_library()
    state.store = store
    state.summary_cache = None
    state.guide_cache = {}


async def fun_find(slug: str) -> Guide | None:
    if slug in state.library:
        return state.library[slug]

    # Generated guides live in a far-away database; they change only when regenerated
    cached = state.guide_cache.get(slug)
    if cached and time.monotonic() - cached[0] < GUIDE_CACHE_SECONDS:
        return cached[1]

    guide = await state.store.get(slug)
    if guide is not None:
        state.guide_cache[slug] = (time.monotonic(), guide)

    return guide


async def fun_select(slug: str) -> Guide:
    guide = await fun_find(slug)
    if guide is None:
        raise ApiError.not_found(f"No guide for '{slug}' yet")

    return guide


async def fun_select_all() -> list[GuideSummary]:
    # Every page renders the sidebar, so cache the list; saving a guide clears it
    cached = state.summary_cache
    if cached and time.monotonic() - cached[0] < SUMMARY_CACHE_SECONDS:
        return cached[1]

    summaries = {slug: GuideSummary.from_guide(guide) for slug, guide in state.library.items()}
    for summary in await state.store.list_summaries():
        summaries.setdefault(summary.slug, summary)

    ordered = sorted(summaries.values(), key=lambda item: (DIFFICULTY_ORDER.index(item.difficulty), item.app_name.lower()))
    state.summary_cache = (time.monotonic(), ordered)

    return ordered


async def fun_save_generated(guide: Guide) -> None:
    await state.store.save(guide)
    state.summary_cache = None
    state.guide_cache[guide.slug] = (time.monotonic(), guide)


def group_by_difficulty(summaries: list[GuideSummary]) -> dict[str, list[GuideSummary]]:
    groups = {difficulty: [] for difficulty in DIFFICULTY_ORDER}
    for summary in summaries:
        groups[summary.difficulty].append(summary)

    return groups


def backed_items(guide: Guide) -> list[Backed]:
    return [
        *guide.prerequisites,
        *guide.steps,
        guide.approval,
        *guide.nuances,
        *guide.blockers,
        *guide.technical,
    ]


def evidence_counts(guide: Guide) -> dict[str, int]:
    counts = {"tested": 0, "sourced": 0, "uncertain": 0}
    for item in backed_items(guide):
        counts[item.evidence] += 1

    return counts


def opened_urls(guide: Guide) -> set[str]:
    """Normalized URLs the agent actually opened: pages it read and links its checks reached."""
    urls = {normalize_url(source.url) for source in guide.sources if source.kind == "fetched"}
    for check in guide.checks:
        if check.passed and check.target.startswith("http"):
            urls.add(normalize_url(check.target))

    return urls


@lru_cache
def fun_render_start_guide() -> Markup:
    """docs/START_HERE.md as HTML. It's our own file, so its HTML is trusted; live-site links become relative."""
    text = START_GUIDE_PATH.read_text(encoding="utf-8").replace(LIVE_BASE_URL, "")

    return Markup(markdown.markdown(text, extensions=["tables"]))


def fun_render_markdown(guide: Guide) -> str:
    template = templates.get_template("exports/guide.md")

    return template.render(guide=guide, counts=evidence_counts(guide))
