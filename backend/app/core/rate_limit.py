"""Sliding-window rate limiter supporting in-memory and atomic Redis backends."""

from __future__ import annotations

import logging
import time
import uuid
from collections import defaultdict, deque
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

logger = logging.getLogger("hireflow.rate_limit")


class RedisSlidingWindowBackend:
    """Atomic Redis sorted-set sliding window counter."""

    def __init__(self, redis_client: Any, window_seconds: int = 60, key_prefix: str = "hf:rl:") -> None:
        self.client = redis_client
        self.window_seconds = window_seconds
        self.key_prefix = key_prefix

    def allow(self, bucket_key: str, limit: int, now: float | None = None) -> bool:
        ts = now if now is not None else time.time()
        cutoff = ts - self.window_seconds
        key = f"{self.key_prefix}{bucket_key}"
        member = f"{ts}:{uuid.uuid4().hex}"
        pipe = self.client.pipeline(transaction=True)
        pipe.zremrangebyscore(key, 0, cutoff)
        pipe.zcard(key)
        pipe.zadd(key, {member: ts})
        pipe.expire(key, self.window_seconds + 5)
        results = pipe.execute()
        current_count = int(results[1])
        return current_count < limit


class SlidingWindowRateLimiter(BaseHTTPMiddleware):
    """Enforces per-client-IP sliding window limits on API traffic.

    Uses Redis when provided (recommended for multi-worker deployments) and
    falls back cleanly to in-memory tracking or fails closed on auth endpoints
    according to ``fail_closed_auth``.
    """

    def __init__(
        self,
        app,
        default_limit: int = 120,
        auth_limit: int = 30,
        window_seconds: int = 60,
        max_tracked_buckets: int = 10_000,
        redis_backend: RedisSlidingWindowBackend | None = None,
        fail_closed_auth: bool = False,
    ) -> None:
        super().__init__(app)
        self.default_limit = default_limit
        self.auth_limit = auth_limit
        self.window_seconds = window_seconds
        self.max_tracked_buckets = max_tracked_buckets
        self.redis_backend = redis_backend
        self.fail_closed_auth = fail_closed_auth
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._requests_since_prune = 0

    def _prune_stale_buckets(self, cutoff: float) -> None:
        stale_keys = [
            key for key, dq in self._hits.items()
            if not dq or dq[-1] < cutoff
        ]
        for key in stale_keys:
            self._hits.pop(key, None)

    def _allow_memory(self, bucket_key: str, limit: int) -> bool:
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
            return False
        hits.append(now)
        return True

    def _check_allowed(self, bucket_key: str, limit: int, is_auth: bool) -> bool:
        if self.redis_backend is not None:
            try:
                return self.redis_backend.allow(bucket_key, limit)
            except Exception as exc:
                logger.warning("redis_rate_limit_unavailable: %s", type(exc).__name__)
                if is_auth and self.fail_closed_auth:
                    return False
        return self._allow_memory(bucket_key, limit)

    async def dispatch(self, request: Request, call_next) -> Response:
        # Use direct socket peer IP; never trust spoofable X-Forwarded-For blindly.
        client_ip = request.client.host if request.client else "unknown"
        is_auth = "/auth/" in request.url.path
        bucket_key = f"{client_ip}:{'auth' if is_auth else 'default'}"
        limit = self.auth_limit if is_auth else self.default_limit

        if not self._check_allowed(bucket_key, limit, is_auth=is_auth):
            return JSONResponse(
                status_code=429,
                content={"error": {"code": "rate_limit_exceeded", "message": "Too many requests. Please slow down."}},
                headers={"Retry-After": str(self.window_seconds)},
            )
        return await call_next(request)
