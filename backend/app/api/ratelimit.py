"""Small in-memory rate limiter for public write endpoints.

Per process (enough for one web instance); keyed by client IP. Behind a proxy
(Render) the client is the LAST X-Forwarded-For entry, the one the platform
appended; earlier entries can be forged by the caller.
"""

import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"


class RateLimiter:
    def __init__(self):
        self._hits: dict[tuple[str, str], deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, name: str, key: str, limit: int, window_s: float) -> None:
        now = time.monotonic()
        with self._lock:
            hits = self._hits[(name, key)]
            while hits and now - hits[0] > window_s:
                hits.popleft()
            if len(hits) >= limit:
                retry = int(window_s - (now - hits[0])) + 1
                raise HTTPException(
                    status_code=429,
                    detail="Too many requests — please try again later.",
                    headers={"Retry-After": str(retry)},
                )
            hits.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


limiter = RateLimiter()


def rate_limit(name: str, limit: int, window_s: float):
    """FastAPI dependency: at most `limit` calls per `window_s` per client IP."""

    def dependency(request: Request) -> None:
        limiter.check(name, client_ip(request), limit, window_s)

    return dependency
