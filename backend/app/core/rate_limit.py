import time
from collections import defaultdict, deque
from threading import Lock
from typing import Optional

from fastapi import HTTPException, Request, status

from app.core.config import get_settings


class InMemoryRateLimiter:
    """Sliding-window rate limiter with optional Redis backing when available."""

    def __init__(self) -> None:
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def check(self, key: str, max_requests: int, window_seconds: int) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._buckets[key]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Rate limit exceeded. Please try again shortly.",
                )
            bucket.append(now)

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


rate_limiter = InMemoryRateLimiter()


def limit_auth_requests(request: Request) -> None:
    """Dependency enforcing rate limiting on auth endpoints."""
    settings = get_settings()
    client_ip = request.client.host if request.client else "unknown"
    rate_limiter.check(
        f"auth:{client_ip}",
        max_requests=settings.rate_limit_auth_requests,
        window_seconds=settings.rate_limit_auth_window_seconds,
    )


def limit_upload_requests(request: Request, user_id: Optional[str] = None) -> None:
    """Dependency enforcing rate limiting on audio upload endpoints."""
    settings = get_settings()
    client_ip = request.client.host if request.client else "unknown"
    key = f"upload:{user_id or client_ip}"
    rate_limiter.check(
        key,
        max_requests=settings.rate_limit_upload_requests,
        window_seconds=settings.rate_limit_upload_window_seconds,
    )
