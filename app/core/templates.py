import re
from pathlib import Path
from urllib.parse import urlparse

from fastapi.templating import Jinja2Templates
from markupsafe import Markup, escape

from app.constants.guide_constants import ACTOR_LABELS, APPROVAL_LABELS, DIFFICULTY_LABELS, EVIDENCE_LABELS
from app.helpers.url_helper import normalize_url, pretty_url

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
URL_PATTERN = re.compile(r"https?://[^\s<>\"'\)\]]+")

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def domain(url: str) -> str:
    host = urlparse(url or "").hostname or url or ""

    return host.removeprefix("www.")


def safe_url(url: str) -> str:
    # Guide fields come from a model; only plain web links may reach an href
    if urlparse(url or "").scheme in ("http", "https"):
        return url

    return "#"


def linkify(text: str) -> Markup:
    escaped = str(escape(text or ""))

    def to_anchor(match: re.Match) -> str:
        raw = match.group(0)
        url = raw.rstrip(".,;:")
        trailing = raw[len(url):]

        return f'<a href="{url}" target="_blank" rel="noopener noreferrer">{url}</a>{trailing}'

    return Markup(URL_PATTERN.sub(to_anchor, escaped))


templates.env.filters["domain"] = domain
templates.env.filters["safe_url"] = safe_url
templates.env.filters["linkify"] = linkify
templates.env.filters["pretty_url"] = pretty_url
templates.env.filters["normalize_url"] = normalize_url
templates.env.globals.update(
    ACTOR_LABELS=ACTOR_LABELS,
    APPROVAL_LABELS=APPROVAL_LABELS,
    DIFFICULTY_LABELS=DIFFICULTY_LABELS,
    EVIDENCE_LABELS=EVIDENCE_LABELS,
)
