"""Generate library guides with the same agent the website uses.

Usage: uv run python -m scripts.build_library github slack "google workspace" --provider anthropic
Guides are written to data/guides/ as JSON with origin "library", ready for human review.
"""

import argparse
import asyncio

from app.config.settings import get_settings
from app.core.logging.logger import setup_logging
from app.helpers.slug_helper import slug_from_query
from app.modules.generate import generate_service
from app.modules.guides import guides_service
from app.modules.guides.guides_store import LIBRARY_DIR, FileGuideStore
from app.utils.llm.llm_factory import get_provider


def describe(event: dict) -> str:
    kind = event["type"]
    if kind == "search":
        return f"search  {event['query']}"

    if kind == "fetch":
        return f"fetch   {event['status']} {event['url']}"

    if kind == "check":
        mark = "pass" if event["passed"] else "fail"
        return f"check   {event['check_id']} {mark} {event['name']}: {event['summary']}"

    return f"{kind:<7} {event.get('message') or event.get('url') or ''}"


async def build_one(query: str, provider_name: str | None) -> None:
    provider = get_provider(provider_name)
    run = generate_service.RunState(query, slug_from_query(query), provider.name, provider.model)
    generate_service.state.runs[run.run_id] = run
    task = asyncio.create_task(generate_service.fun_execute(run, provider))
    async for event in generate_service.fun_stream(run.run_id):
        if event["type"] != "ping":
            print(f"[{event['at']:>6}s] {describe(event)}", flush=True)

    await task
    guide = await guides_service.state.store.get(run.slug)
    if guide is None:
        return

    guide.meta.origin = "library"
    await guides_service.state.store.save(guide)
    print(f"saved data/guides/{run.slug}.json ({guide.verdict.difficulty}, {guide.meta.evidence_adjustments} evidence adjustments)")


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("apps", nargs="+")
    parser.add_argument("--provider", default=None)
    args = parser.parse_args()

    setup_logging(get_settings().log_level)
    guides_service.init_guides(FileGuideStore(LIBRARY_DIR))
    for query in args.apps:
        await build_one(query, args.provider)


if __name__ == "__main__":
    asyncio.run(main())
