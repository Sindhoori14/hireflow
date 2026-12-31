"""Lightweight in-memory sliding-window rate limiter middleware."""

import time
from collections import defaultdict, deque

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response


class SlidingWindowRateLimiter(BaseHTTPMiddleware):
    """Enforces per-client-IP sliding window limits on API traffic."""

    def __init__(
        self,
        app,
        default_limit: int = 120,
        auth_limit: int = 30,
        window_seconds: int = 60,
        max_tracked_buckets: int = 10_000,
    ) -> None:
        super().__init__(app)
        self.default_limit = default_limit
        self.auth_limit = auth_limit
        self.window_seconds = window_seconds
        self.max_tracked_buckets = max_tracked_buckets
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._requests_since_prune = 0

    def _prune_stale_buckets(self, cutoff: float) -> None:
        stale_keys = [
            key for key, dq in self._hits.items()
            if not dq or dq[-1] < cutoff
        ]
        for key in stale_keys:
            self._hits.pop(key, None)

    async def dispatch(self, request: Request, call_next) -> Response:
        client_ip = request.client.host if request.client else "unknown"
        is_auth = "/auth/" in request.url.path
        bucket_key = f"{client_ip}:{'auth' if is_auth else 'default'}"
        limit = self.auth_limit if is_auth else self.default_limit

        now = time.monotonic()
        cutoff = now - self.window_seconds

        self._requests_since_prune += 1
        if self._requests_since_prune >= 500 or len(self._hits) > self.max_tracked_buckets:
            self._prune_stale_buckets(cutoff)
            self._requests_since_prune = 0

        hits = self._hits[bucket_key]
        while hits and hits[0] < cutoff:
            hits.popleft()

        if len(hits) >= limit:
            return JSONResponse(
                status_code=429,
                content={"error": {"code": "rate_limit_exceeded", "message": "Too many requests. Please slow down."}},
                headers={"Retry-After": str(self.window_seconds)},
            )
        hits.append(now)
        return await call_next(request)
