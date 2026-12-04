"""Convert guides written before steps became bullet actions (step "detail" text) to the current schema.

Usage: uv run python -m scripts.migrate_steps OLD_DIR
Each sentence of a step's detail becomes one action; the first URL in a sentence becomes its link.
No model is called, so wording is unchanged. Regenerating a guide gives better bullets and deep links.
"""

import json
import re
import sys
from pathlib import Path

from app.modules.guides.guides_schemas import Guide
from app.modules.guides.guides_store import LIBRARY_DIR

URL_PATTERN = re.compile(r"https?://[^\s<>\"'\)\]]+")
SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")


def to_actions(detail: str) -> list[dict]:
    actions = []
    for sentence in SENTENCE_BREAK.split(detail.strip()):
        sentence = sentence.strip()
        if not sentence:
            continue

        match = URL_PATTERN.search(sentence)
        url = match.group(0).rstrip(".,;:") if match else ""
        actions.append({"text": sentence, "url": url})

    return actions


def migrate(path: Path) -> Guide:
    data = json.loads(path.read_text(encoding="utf-8"))
    for step in data["steps"]:
        if "actions" not in step:
            step["actions"] = to_actions(step.pop("detail", ""))
            step["note"] = ""

    data["meta"]["origin"] = "library"

    return Guide.model_validate(data)


def main() -> None:
    source_dir = Path(sys.argv[1])
    for path in sorted(source_dir.glob("*.json")):
        guide = migrate(path)
        target = LIBRARY_DIR / path.name
        target.write_text(guide.model_dump_json(indent=2), encoding="utf-8")
        print(f"migrated {path.name}: {len(guide.steps)} steps")


if __name__ == "__main__":
    main()
