"""Refresh the Composio section of library guides without regenerating them (no model calls).

Usage: uv run python -m scripts.refresh_composio
Uses Composio's toolkit API when COMPOSIO_API_KEY is set, otherwise the public managed-auth directory.
"""

import asyncio

from app.modules.generate.generate_tools import composio_directory
from app.modules.guides.guides_store import LIBRARY_DIR, load_library


async def main() -> None:
    for slug, guide in load_library().items():
        status, ok = await composio_directory.lookup(slug, guide.app_name)
        if not ok:
            print(f"{slug}: Composio did not answer, left unchanged")
            continue

        guide.composio = status
        (LIBRARY_DIR / f"{slug}.json").write_text(guide.model_dump_json(indent=2), encoding="utf-8")
        modes = ", ".join(scheme.mode for scheme in status.auth_schemes) or "-"
        print(f"{slug}: managed_oauth={status.managed_oauth} via {status.checked_via}; schemes: {modes}")


if __name__ == "__main__":
    asyncio.run(main())
