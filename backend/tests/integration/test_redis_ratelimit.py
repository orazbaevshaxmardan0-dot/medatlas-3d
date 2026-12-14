from __future__ import annotations

import os
import uuid

import pytest
from redis.asyncio import Redis
from redis.exceptions import ConnectionError as RedisConnectionError

from app.core.config import Settings
from app.core.ratelimit import RedisRateLimiter

pytestmark = pytest.mark.integration


async def test_redis_sliding_window() -> None:
    redis: Redis = Redis.from_url(Settings(app_env="test").redis_url)
    try:
        await redis.ping()
    except (RedisConnectionError, OSError):
        await redis.aclose()
        if os.environ.get("REQUIRE_INTEGRATION") == "1":
            raise
        pytest.skip("Redis not reachable; run docker compose up -d")
    key = f"test:{uuid.uuid4().hex}"
    limiter = RedisRateLimiter(redis)
    try:
        results = [await limiter.hit(key, 3, 60) for _ in range(4)]
        assert results[:3] == [None, None, None]
        assert results[3] is not None and 1 <= results[3] <= 61
        assert 0 < await redis.ttl(f"rl:{key}") <= 60
        assert await limiter.hit(f"{key}:other", 3, 60) is None
    finally:
        await redis.delete(f"rl:{key}", f"rl:{key}:other")
        await redis.aclose()
