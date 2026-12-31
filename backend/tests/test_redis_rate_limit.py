"""Unit tests for Redis-backed sliding-window rate limiting and fallback behavior."""

from app.core.rate_limit import RedisSlidingWindowBackend, SlidingWindowRateLimiter


class _FakePipeline:
    def __init__(self, store: dict[str, list[tuple[str, float]]]):
        self.store = store
        self.ops: list[tuple] = []

    def zremrangebyscore(self, key: str, _min: float, max_score: float):
        self.ops.append(("trim", key, max_score))
        return self

    def zcard(self, key: str):
        self.ops.append(("card", key))
        return self

    def zadd(self, key: str, mapping: dict[str, float]):
        self.ops.append(("add", key, mapping))
        return self

    def expire(self, key: str, ttl: int):
        self.ops.append(("expire", key, ttl))
        return self

    def execute(self):
        results = []
        for op in self.ops:
            kind = op[0]
            if kind == "trim":
                _, key, max_score = op
                items = self.store.get(key, [])
                self.store[key] = [(m, s) for m, s in items if s > max_score]
                results.append(len(items) - len(self.store[key]))
            elif kind == "card":
                results.append(len(self.store.get(op[1], [])))
            elif kind == "add":
                _, key, mapping = op
                self.store.setdefault(key, []).extend(mapping.items())
                results.append(len(mapping))
            elif kind == "expire":
                results.append(True)
        return results


class _FakeRedis:
    def __init__(self, fail: bool = False):
        self.store: dict[str, list[tuple[str, float]]] = {}
        self.fail = fail

    def pipeline(self, transaction: bool = True):
        _ = transaction
        if self.fail:
            raise ConnectionError("redis down")
        return _FakePipeline(self.store)


def test_redis_sliding_window_enforces_limit_and_expires_old_entries():
    redis_client = _FakeRedis()
    backend = RedisSlidingWindowBackend(redis_client, window_seconds=60)
    assert backend.allow("ip1:auth", limit=2, now=100.0) is True
    assert backend.allow("ip1:auth", limit=2, now=110.0) is True
    assert backend.allow("ip1:auth", limit=2, now=120.0) is False
    # After the 60s window passes, older entries are trimmed and allowed again
    assert backend.allow("ip1:auth", limit=2, now=175.0) is True


def test_rate_limiter_falls_back_to_memory_when_redis_unavailable():
    backend = RedisSlidingWindowBackend(_FakeRedis(fail=True), window_seconds=60)
    limiter = SlidingWindowRateLimiter(app=None, default_limit=2, auth_limit=1, redis_backend=backend, fail_closed_auth=False)
    assert limiter._check_allowed("ip1:default", limit=2, is_auth=False) is True
    assert limiter._check_allowed("ip1:auth", limit=1, is_auth=True) is True
    assert limiter._check_allowed("ip1:auth", limit=1, is_auth=True) is False


def test_rate_limiter_fails_closed_for_auth_when_configured():
    backend = RedisSlidingWindowBackend(_FakeRedis(fail=True), window_seconds=60)
    limiter = SlidingWindowRateLimiter(app=None, default_limit=2, auth_limit=5, redis_backend=backend, fail_closed_auth=True)
    assert limiter._check_allowed("ip1:auth", limit=5, is_auth=True) is False
    # Non-auth endpoint still falls back to in-memory
    assert limiter._check_allowed("ip1:default", limit=2, is_auth=False) is True
