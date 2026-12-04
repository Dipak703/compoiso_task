import asyncio
import logging
import time
import uuid
from datetime import UTC, date, datetime

from app.config.settings import get_settings
from app.core.http.api_error import ApiError
from app.helpers.rate_limit_helper import RateLimiter
from app.helpers.slug_helper import slug_from_query
from app.helpers.url_helper import normalize_url
from app.modules.generate.generate_prompts import SYSTEM_PROMPT, build_prompt, composio_brief
from app.modules.generate.generate_schemas import GenerateStartRequest, GenerateStartResult
from app.modules.generate.generate_tools import TOOL_SPECS, ResearchToolbox, composio_directory
from app.modules.guides import guides_service
from app.modules.guides.guides_schemas import Backed, Check, Guide, GuideDraft, GuideMeta, Source
from app.utils.llm.llm_base import LLMError, short
from app.utils.llm.llm_factory import get_provider

logger = logging.getLogger(__name__)

TERMINAL_EVENTS = ("done", "error")
RUN_TTL_SECONDS = 3600
RUN_DEADLINE_SECONDS = 300


class RunState:
    def __init__(self, query: str, slug: str, provider: str, model: str):
        self.run_id = uuid.uuid4().hex[:12]
        self.query = query
        self.slug = slug
        self.provider = provider
        self.model = model
        self.created = time.monotonic()
        self.events: list[dict] = []
        self.finished = False
        self.changed = asyncio.Condition()

    async def emit(self, event: dict) -> None:
        event = {**event, "at": round(time.monotonic() - self.created, 1)}
        async with self.changed:
            self.events.append(event)
            if event["type"] in TERMINAL_EVENTS:
                self.finished = True

            self.changed.notify_all()


class GenerateState:
    def __init__(self):
        self.runs: dict[str, RunState] = {}
        self.tasks: set[asyncio.Task] = set()
        self.limiter: RateLimiter | None = None

    def get_limiter(self) -> RateLimiter:
        if self.limiter is None:
            settings = get_settings()
            self.limiter = RateLimiter(
                settings.generate_rate_limit_per_hour,
                settings.generate_global_limit_per_hour,
                settings.generate_global_limit_per_day,
            )

        return self.limiter

    def active_count(self) -> int:
        return sum(1 for run in self.runs.values() if not run.finished)

    def prune(self) -> None:
        now = time.monotonic()
        for run_id in [key for key, run in self.runs.items() if run.finished and now - run.created > RUN_TTL_SECONDS]:
            del self.runs[run_id]


state = GenerateState()


async def fun_start(body: GenerateStartRequest, client_key: str) -> GenerateStartResult:
    slug = slug_from_query(body.query)
    if not slug:
        raise ApiError.unprocessable("Enter an app name or website", [{"field": "query", "message": "Not a usable app name"}])

    existing = await guides_service.fun_find(slug)
    if existing:
        return GenerateStartResult(existing_slug=slug, url=f"/guides/{slug}")

    provider = get_provider(body.provider)
    state.prune()
    if state.active_count() >= get_settings().generate_max_concurrent:
        raise ApiError.too_many_requests("The agent is already researching several apps. Try again in a minute.")

    state.get_limiter().check(client_key)
    run = RunState(body.query.strip(), slug, provider.name, provider.model)
    state.runs[run.run_id] = run
    task = asyncio.create_task(fun_execute(run, provider))
    state.tasks.add(task)
    task.add_done_callback(state.tasks.discard)

    return GenerateStartResult(run_id=run.run_id, url=f"/generate/{run.run_id}")


def fun_get_run(run_id: str) -> RunState:
    run = state.runs.get(run_id)
    if run is None:
        raise ApiError.not_found("This run is no longer available. Runs are kept for an hour.")

    return run


async def fun_stream(run_id: str, start: int = 0):
    """Yield (index, event) from `start`, so a reconnecting browser resumes without repeats.

    (None, None) is a keep-alive while the run is quiet.
    """
    run = fun_get_run(run_id)
    index = max(start, 0)
    while True:
        timed_out = False
        async with run.changed:
            if index >= len(run.events) and not run.finished:
                try:
                    await asyncio.wait_for(run.changed.wait(), timeout=15)
                except TimeoutError:
                    timed_out = True

            first = index
            pending = run.events[index:]
            index = len(run.events)
            finished = run.finished

        if timed_out and not pending:
            yield None, None
            continue

        for offset, event in enumerate(pending):
            yield first + offset, event

        if finished and index >= len(run.events):
            return


async def fun_execute(run: RunState, provider) -> None:
    settings = get_settings()
    started = time.monotonic()
    toolbox = ResearchToolbox(run.emit, settings.agent_max_fetches)
    try:
        await run.emit({"type": "status", "message": f"Researching {run.query} with {provider.model}"})
        await run.emit({"type": "status", "message": "Checking Composio's managed OAuth directory"})
        composio, lookup_ok = await composio_directory.lookup(run.slug, run.query)
        if composio.checked_via == "api":
            composio_check = toolbox.record_check("Composio toolkit API", f"Composio API: toolkits/{composio.toolkit_slug}", lookup_ok, short(composio.detail, 300))
        else:
            composio_check = toolbox.record_check("Composio managed OAuth directory", composio.source_url, lookup_ok, short(composio.detail, 300))
            if lookup_ok:
                toolbox.sources[composio.source_url] = Source(url=composio.source_url, title="Composio: Managed OAuth apps", kind="fetched", status_code=200)

        await toolbox.emit_check(composio_check)
        prompt = build_prompt(run.query, run.slug, composio_brief(composio), composio_check.check_id, date.today().isoformat())
        async with asyncio.timeout(RUN_DEADLINE_SECONDS):
            agent_run = await provider.run_agent(
                system=SYSTEM_PROMPT,
                prompt=prompt,
                tools=TOOL_SPECS,
                execute_tool=toolbox.execute,
                output_model=GuideDraft,
                on_event=run.emit,
                max_turns=settings.agent_max_turns,
            )

        await run.emit({"type": "status", "message": "Checking every claim against what the agent actually saw"})
        draft, adjustments = enforce_evidence(agent_run.output, toolbox.sources, agent_run.search_results, toolbox.checks)
        guide = Guide(
            **draft.model_dump(),
            slug=run.slug,
            composio=composio,
            sources=_cited_sources(draft, toolbox.sources, agent_run.search_results),
            checks=toolbox.checks,
            research_log=[event for event in run.events if event["type"] != "note"],
            meta=GuideMeta(
                origin="generated",
                query=run.query,
                provider=provider.name,
                model=provider.model,
                generated_at=datetime.now(UTC).isoformat(timespec="seconds"),
                duration_seconds=round(time.monotonic() - started, 1),
                evidence_adjustments=adjustments,
            ),
        )
        await guides_service.fun_save_generated(guide)
        if adjustments:
            await run.emit({"type": "status", "message": f"Downgraded {adjustments} claim(s) whose sources the agent never actually saw"})

        await run.emit({"type": "done", "slug": run.slug, "url": f"/guides/{run.slug}"})
    except (LLMError, ApiError) as exc:
        await run.emit({"type": "error", "message": str(exc)})
    except TimeoutError:
        await run.emit({"type": "error", "message": f"The agent took longer than {RUN_DEADLINE_SECONDS // 60} minutes and was stopped. Try again."})
    except Exception:
        logger.exception("Generation failed for %s", run.query)
        await run.emit({"type": "error", "message": "The agent hit an unexpected error. Try again."})
    finally:
        await toolbox.close()


def enforce_evidence(
    draft: GuideDraft,
    fetched: dict[str, Source],
    search_results: dict[str, str],
    checks: list[Check],
) -> tuple[GuideDraft, int]:
    """Make each claim's evidence label match what the run actually observed."""
    seen = {normalize_url(url) for url in [*fetched, *search_results]}
    passed_checks = {check.check_id for check in checks if check.passed}
    adjustments = 0
    items: list[Backed] = [
        *draft.prerequisites,
        *draft.steps,
        draft.approval,
        *draft.nuances,
        *draft.blockers,
        *draft.technical,
    ]
    for item in items:
        kept_urls = [url for url in item.source_urls if normalize_url(url) in seen]
        kept_checks = [check_id for check_id in item.check_ids if check_id in passed_checks]
        evidence = item.evidence
        if evidence == "tested" and not kept_checks:
            evidence = "sourced" if kept_urls else "uncertain"

        if evidence == "sourced" and not kept_urls:
            evidence = "uncertain"

        if evidence != item.evidence or len(kept_urls) != len(item.source_urls):
            adjustments += 1

        item.evidence = evidence
        item.source_urls = kept_urls
        item.check_ids = kept_checks

    return draft, adjustments


def _cited_sources(draft: GuideDraft, fetched: dict[str, Source], search_results: dict[str, str]) -> list[Source]:
    sources: dict[str, Source] = {}
    for source in fetched.values():
        sources.setdefault(normalize_url(source.url), source)

    cited = set()
    for item in [*draft.prerequisites, *draft.steps, draft.approval, *draft.nuances, *draft.blockers, *draft.technical]:
        cited.update(normalize_url(url) for url in item.source_urls)

    for url, title in search_results.items():
        key = normalize_url(url)
        if key in cited and key not in sources:
            sources[key] = Source(url=url, title=title, kind="search_result")

    return list(sources.values())
