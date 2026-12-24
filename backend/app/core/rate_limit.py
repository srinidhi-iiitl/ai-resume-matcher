import threading
import time
from collections import defaultdict, deque
from fastapi import Request

from app.core.config import get_settings
from app.core.errors import RateLimitError


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter keyed by client IP + bucket."""

    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, limit: int, window_seconds: int) -> None:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            dq = self._hits[key]
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= limit:
                raise RateLimitError(
                    f"Rate limit exceeded ({limit} requests per {window_seconds}s). Please wait and try again."
                )
            dq.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = SlidingWindowRateLimiter()


def check_rate_limit(request: Request, bucket: str = "default", limit_override: int | None = None) -> None:
    settings = get_settings()
    if settings.environment == "test":
        return
    client_ip = request.client.host if request.client else "unknown"
    limit = limit_override if limit_override is not None else settings.rate_limit_requests
    rate_limiter.check(f"{bucket}:{client_ip}", limit, settings.rate_limit_window_seconds)
