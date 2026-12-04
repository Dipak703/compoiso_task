import time
from collections import deque

from fastapi import Request

from app.config.settings import get_settings
from app.core.http.api_error import ApiError


class RateLimiter:
    """In-memory sliding windows: per client per hour, global per hour, global per day.

    Good enough for one process; resets on restart. It guards cost, not abuse.
    """

    def __init__(self, per_key_limit: int, global_hourly_limit: int, global_daily_limit: int):
        self.per_key_limit = per_key_limit
        self.global_hourly_limit = global_hourly_limit
        self.global_daily_limit = global_daily_limit
        self._hits: dict[str, deque] = {}
        self._hourly: deque = deque()
        self._daily: deque = deque()

    @staticmethod
    def _trim(hits: deque, now: float, window: int) -> None:
        while hits and now - hits[0] > window:
            hits.popleft()

    def check(self, key: str) -> None:
        now = time.monotonic()
        self._trim(self._hourly, now, 3600)
        self._trim(self._daily, now, 86400)
        if len(self._hourly) >= self.global_hourly_limit or len(self._daily) >= self.global_daily_limit:
            raise ApiError.too_many_requests("The live agent has hit its usage limit for now. Browse the library or try again later.")

        key_hits = self._hits.get(key, deque())
        self._trim(key_hits, now, 3600)
        if len(key_hits) >= self.per_key_limit:
            raise ApiError.too_many_requests("You've hit the hourly limit for new guides. Try again later.")

        key_hits.append(now)
        self._hits[key] = key_hits
        self._hourly.append(now)
        self._daily.append(now)
        for stale_key in [item for item, hits in self._hits.items() if not hits or now - hits[-1] > 3600]:
            del self._hits[stale_key]


def client_ip(request: Request) -> str:
    """Behind a proxy, trust only the address the proxy itself appended (the rightmost entry).

    Entries to the left come from the client and can be forged to dodge the per-IP limit.
    """
    if get_settings().trust_proxy:
        forwarded = [part.strip() for part in request.headers.get("x-forwarded-for", "").split(",") if part.strip()]
        if forwarded:
            return forwarded[-1]

    return request.client.host if request.client else "unknown"
