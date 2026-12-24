"""Lightweight in-memory sliding-window rate limiter (CPU/RAM friendly)."""

from collections import defaultdict, deque
from threading import Lock
import time

from fastapi import Request
from fastapi.responses import JSONResponse

_buckets: dict[str, deque[float]] = defaultdict(deque)
_lock = Lock()

# (path_prefix, max_requests, window_seconds)
RATE_RULES: list[tuple[str, int, int]] = [
    ("/api/auth/login", 20, 60),
    ("/api/auth/register", 10, 60),
    ("/api/documents/verify", 30, 60),
]


async def rate_limit_middleware(request: Request, call_next):
    path = request.url.path
    matched_rule = None
    for prefix, limit, window in RATE_RULES:
        if path.startswith(prefix) and request.method in ("POST", "PUT"):
            matched_rule = (prefix, limit, window)
            break

    if matched_rule:
        prefix, limit, window = matched_rule
        client_ip = request.client.host if request.client else "unknown"
        key = f"{client_ip}:{prefix}"
        now = time.monotonic()
        with _lock:
            q = _buckets[key]
            while q and now - q[0] > window:
                q.popleft()
            if len(q) >= limit:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too many requests. Please wait a moment and try again."},
                )
            q.append(now)

    return await call_next(request)
