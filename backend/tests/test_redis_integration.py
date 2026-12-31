"""Real Redis integration tests for atomic sliding-window rate limiting.

Runs automatically in CI against the redis:7-alpine service container, and skips
honestly when no live Redis server is reachable in a local environment.
"""

import os
import time
import uuid

import pytest

from app.core.rate_limit import RedisSlidingWindowBackend

REDIS_URL = os.getenv("TEST_REDIS_URL", os.getenv("REDIS_URL", "redis://localhost:6379/15"))


def _get_live_redis():
    import redis

    client = redis.Redis.from_url(REDIS_URL, socket_connect_timeout=0.5, socket_timeout=0.5)
    client.ping()
    return client


@pytest.fixture
def live_redis():
    try:
        client = _get_live_redis()
    except Exception:
        pytest.skip(f"Live Redis server not reachable at {REDIS_URL}")
    yield client


def test_live_redis_sliding_window_limit_and_expiration(live_redis) -> None:
    prefix = f"hf:test:{uuid.uuid4().hex}:"
    bucket = "client1:auth"
    backend = RedisSlidingWindowBackend(live_redis, window_seconds=1, key_prefix=prefix)
    try:
        assert backend.allow(bucket, limit=2) is True
        assert backend.allow(bucket, limit=2) is True
        assert backend.allow(bucket, limit=2) is False
        time.sleep(1.15)
        assert backend.allow(bucket, limit=2) is True
    finally:
        live_redis.delete(f"{prefix}{bucket}")
