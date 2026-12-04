import re
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator

NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 .&+'()\-]{1,59}$")


class GenerateStartRequest(BaseModel):
    query: str = Field(min_length=2, max_length=200, description="App name or website")
    provider: str | None = Field(default=None, max_length=20)

    @field_validator("query")
    @classmethod
    def check_query(cls, value: str) -> str:
        """Accept an app name or a bare website, nothing that reads like instructions."""
        value = " ".join(value.split())
        if "://" in value or ("." in value and " " not in value):
            url = value if "://" in value else f"https://{value}"
            parsed = urlparse(url)
            if " " in value or parsed.scheme not in ("http", "https") or not parsed.hostname or "." not in parsed.hostname:
                raise ValueError("Enter an app name or a website like shopify.com")

            return value

        if not NAME_PATTERN.match(value) or len(value.split()) > 6:
            raise ValueError("Enter just the app name (letters, numbers, spaces) or its website")

        return value


class GenerateStartResult(BaseModel):
    run_id: str | None = None
    existing_slug: str | None = None
    url: str
