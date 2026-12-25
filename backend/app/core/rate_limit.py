import ipaddress
import math
import threading
import time
from collections import defaultdict, deque
from fastapi import Request

from app.core.config import get_settings
from app.core.errors import RateLimitError


def _parse_trusted_networks(raw: str) -> list[ipaddress.IPv4Network | ipaddress.IPv6Network]:
    nets: list[ipaddress.IPv4Network | ipaddress.IPv6Network] = []
    for entry in raw.split(","):
        item = entry.strip()
        if not item:
            continue
        try:
            nets.append(ipaddress.ip_network(item, strict=False))
        except ValueError:
            continue
    return nets


def _is_trusted_proxy(ip_str: str, networks: list[ipaddress.IPv4Network | ipaddress.IPv6Network]) -> bool:
    try:
        addr = ipaddress.ip_address(ip_str)
    except ValueError:
        return False
    return any(addr in net for net in networks)


def resolve_client_ip(request: Request, trusted_proxy_raw: str | None = None) -> str:
    """
    Resolve the real client IP safely behind a trusted reverse proxy (e.g., Nginx).

    Anti-spoofing rule:
    - If the immediate peer (`request.client.host`) is NOT in `trusted_proxy_ips`,
      ignore `X-Forwarded-For` / `X-Real-IP` completely.
    - If the immediate peer IS a trusted proxy, walk `X-Forwarded-For` from
      right-to-left, skipping trusted proxy hops, and return the first untrusted
      client IP address.
    """
    direct_ip = request.client.host if request.client and request.client.host else "unknown"
    raw_cfg = trusted_proxy_raw if trusted_proxy_raw is not None else get_settings().trusted_proxy_ips
    trusted_nets = _parse_trusted_networks(raw_cfg)

    if not _is_trusted_proxy(direct_ip, trusted_nets):
        return direct_ip

    xff = request.headers.get("x-forwarded-for", "")
    if xff:
        hops = [h.strip() for h in xff.split(",") if h.strip()]
        for hop in reversed(hops):
            if not _is_trusted_proxy(hop, trusted_nets):
                return hop
        # If every hop in XFF is a trusted/private address (e.g., local Docker test),
        # keep the left-most valid address rather than collapsing unrelated users.
        for hop in hops:
            try:
                ipaddress.ip_address(hop)
                return hop
            except ValueError:
                continue

    x_real = request.headers.get("x-real-ip", "").strip()
    if x_real:
        try:
            ipaddress.ip_address(x_real)
            return x_real
        except ValueError:
            pass

    return direct_ip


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
                retry_after = max(1, math.ceil(window_seconds - (now - dq[0])))
                raise RateLimitError(
                    f"Rate limit exceeded ({limit} requests per {window_seconds}s). "
                    f"Please retry in {retry_after}s.",
                    retry_after_seconds=retry_after,
                )
            dq.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = SlidingWindowRateLimiter()


def check_rate_limit(
    request: Request,
    bucket: str = "default",
    limit_override: int | None = None,
    subject_key: str | None = None,
) -> None:
    settings = get_settings()
    if settings.environment == "test":
        return
    client_id = subject_key or resolve_client_ip(request, settings.trusted_proxy_ips)
    limit = limit_override if limit_override is not None else settings.rate_limit_requests
    rate_limiter.check(f"{bucket}:{client_id}", limit, settings.rate_limit_window_seconds)
