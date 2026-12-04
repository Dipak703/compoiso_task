import pytest

from app.helpers.slug_helper import slug_from_query
from app.helpers.url_safety_helper import UnsafeUrlError, ensure_public_url


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("Shopify", "shopify"),
        ("shopify.com", "shopify"),
        ("https://www.shopify.com/partners", "shopify"),
        ("developers.notion.com", "notion"),
        ("Microsoft Outlook", "microsoft-outlook"),
        ("notion.so", "notion"),
        ("  Google Calendar  ", "google-calendar"),
    ],
)
def test_slug_from_query(query, expected):
    assert slug_from_query(query) == expected


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost:8000/admin",
        "http://127.0.0.1/",
        "http://10.0.0.5/",
        "http://192.168.1.1/",
        "http://169.254.169.254/latest/meta-data/",
        "http://[::1]/",
        "file:///etc/passwd",
        "ftp://example.com/",
        "http://printer.local/",
    ],
)
async def test_ensure_public_url_blocks_private_targets(url):
    with pytest.raises(UnsafeUrlError):
        await ensure_public_url(url)


async def test_ensure_public_url_allows_public_ip():
    assert await ensure_public_url("https://1.1.1.1/") == "https://1.1.1.1/"
