from urllib.parse import urlparse


def normalize_url(url: str) -> str:
    """Comparable form of a URL: no scheme, no www, no fragment, no trailing slash."""
    parsed = urlparse((url or "").strip())
    host = (parsed.hostname or "").lower().removeprefix("www.")
    path = parsed.path.rstrip("/")
    query = f"?{parsed.query}" if parsed.query else ""

    return f"{host}{path}{query}"


def pretty_url(url: str, limit: int = 64) -> str:
    """Short, readable link label: host and path, without scheme or query."""
    parsed = urlparse((url or "").strip())
    label = (parsed.hostname or "").removeprefix("www.") + parsed.path.rstrip("/")
    if len(label) <= limit:
        return label

    return label[: limit - 1] + "…"
