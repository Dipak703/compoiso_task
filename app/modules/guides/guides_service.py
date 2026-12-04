from app.constants.guide_constants import DIFFICULTY_ORDER
from app.core.http.api_error import ApiError
from app.core.templates import templates
from app.helpers.url_helper import normalize_url
from app.modules.guides.guides_schemas import Backed, Guide, GuideSummary
from app.modules.guides.guides_store import FileGuideStore, PostgresGuideStore, load_library


class GuideState:
    def __init__(self):
        self.library: dict[str, Guide] = {}
        self.store: FileGuideStore | PostgresGuideStore = FileGuideStore()


state = GuideState()


def init_guides(store: FileGuideStore | PostgresGuideStore) -> None:
    state.library = load_library()
    state.store = store


def to_summary(guide: Guide) -> GuideSummary:
    return GuideSummary(
        slug=guide.slug,
        app_name=guide.app_name,
        category=guide.category,
        difficulty=guide.verdict.difficulty,
        one_line=guide.verdict.one_line,
        hands_on_time=guide.verdict.hands_on_time,
        approval_wait=guide.verdict.approval_wait,
        origin=guide.meta.origin,
        reviewed=bool(guide.review and guide.review.reviewed),
    )


async def fun_find(slug: str) -> Guide | None:
    if slug in state.library:
        return state.library[slug]

    return await state.store.get(slug)


async def fun_select(slug: str) -> Guide:
    guide = await fun_find(slug)
    if guide is None:
        raise ApiError.not_found(f"No guide for '{slug}' yet")

    return guide


async def fun_select_all() -> list[GuideSummary]:
    guides = dict(state.library)
    for guide in await state.store.list():
        if guide.slug not in guides:
            guides[guide.slug] = guide

    summaries = [to_summary(guide) for guide in guides.values()]
    summaries.sort(key=lambda item: (DIFFICULTY_ORDER.index(item.difficulty), item.app_name.lower()))

    return summaries


async def fun_save_generated(guide: Guide) -> None:
    await state.store.save(guide)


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


def fun_render_markdown(guide: Guide) -> str:
    template = templates.get_template("exports/guide.md")

    return template.render(guide=guide, counts=evidence_counts(guide))
