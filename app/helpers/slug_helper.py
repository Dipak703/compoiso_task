import re
from urllib.parse import urlparse

GENERIC_SUBDOMAINS = {"www", "app", "api", "dev", "developer", "developers", "docs", "auth", "login", "my"}


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")

    return slug[:60]


def looks_like_url(text: str) -> bool:
    candidate = text.strip().lower()
    if "://" in candidate:
        return True

    return " " not in candidate and re.search(r"\.[a-z]{2,}(/|$)", candidate) is not None


def slug_from_query(query: str) -> str:
    """Turn "Shopify", "shopify.com" or "https://www.shopify.com/partners" into "shopify"."""
    text = query.strip()
    if not looks_like_url(text):
        return slugify(text)

    url = text if "://" in text else f"https://{text}"
    host = (urlparse(url).hostname or "").lower()
    labels = [label for label in host.split(".") if label and label not in GENERIC_SUBDOMAINS]
    if len(labels) >= 2:
        return slugify(labels[-2])

    if labels:
        return slugify(labels[0])

    return slugify(text)
