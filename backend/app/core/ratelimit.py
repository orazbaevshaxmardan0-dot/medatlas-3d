"""Sliding-window rate limiter on Redis sorted sets (SRS SEC-01)."""

from __future__ import annotations

import time
import uuid
from typing import Protocol

from app.core.errors import AppError


class RateLimiter(Protocol):
    async def hit(self, key: str, limit: int, window_seconds: int) -> int | None:
        """Record one request. Return seconds to wait if the limit is exceeded, else None."""
        ...


class RedisRateLimiter:
    def __init__(self, redis: object) -> None:
        self._redis = redis

    async def hit(self, key: str, limit: int, window_seconds: int) -> int | None:
        now = time.time()
        redis_key = f"rl:{key}"
        pipe = self._redis.pipeline()  # type: ignore[attr-defined]
        pipe.zremrangebyscore(redis_key, 0, now - window_seconds)
        pipe.zadd(redis_key, {f"{now}:{uuid.uuid4().hex}": now})
        pipe.zcard(redis_key)
        pipe.zrange(redis_key, 0, 0, withscores=True)
        pipe.expire(redis_key, window_seconds)
        _, _, count, oldest, _ = await pipe.execute()
        if int(count) <= limit:
            return None
        oldest_ts = float(oldest[0][1]) if oldest else now
        return max(1, int(oldest_ts + window_seconds - now) + 1)


class MemoryRateLimiter:
    """In-process limiter for unit tests (same semantics, no Redis)."""

    def __init__(self) -> None:
        self._hits: dict[str, list[float]] = {}

    async def hit(self, key: str, limit: int, window_seconds: int) -> int | None:
        now = time.time()
        hits = [t for t in self._hits.get(key, []) if t > now - window_seconds]
        hits.append(now)
        self._hits[key] = hits
        if len(hits) <= limit:
            return None
        return max(1, int(hits[0] + window_seconds - now) + 1)


def too_many_requests(retry_after: int) -> AppError:
    return AppError(
        429,
        "RATE_LIMITED",
        "Too many requests, try again later.",
        headers={"Retry-After": str(retry_after)},
    )


class Counter(Protocol):
    """Daily usage counters (AI quota, SRS §3.8 step 1)."""

    async def incr(self, key: str, ttl_seconds: int) -> int: ...

    async def decr(self, key: str) -> None: ...

    async def get(self, key: str) -> int: ...


class RedisCounter:
    def __init__(self, redis: object) -> None:
        self._redis = redis

    async def incr(self, key: str, ttl_seconds: int) -> int:
        pipe = self._redis.pipeline()  # type: ignore[attr-defined]
        pipe.incr(key)
        pipe.expire(key, ttl_seconds, nx=True)
        value, _ = await pipe.execute()
        return int(value)

    async def decr(self, key: str) -> None:
        await self._redis.decr(key)  # type: ignore[attr-defined]

    async def get(self, key: str) -> int:
        value = await self._redis.get(key)  # type: ignore[attr-defined]
        return int(value) if value is not None else 0


class MemoryCounter:
    def __init__(self) -> None:
        self.values: dict[str, int] = {}

    async def incr(self, key: str, ttl_seconds: int) -> int:
        self.values[key] = self.values.get(key, 0) + 1
        return self.values[key]

    async def decr(self, key: str) -> None:
        self.values[key] = self.values.get(key, 0) - 1

    async def get(self, key: str) -> int:
        return self.values.get(key, 0)
