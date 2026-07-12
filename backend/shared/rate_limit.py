"""Redis-backed fixed-window rate limiting (§13 — per-account submission caps)."""

import time

import redis.asyncio as redis
from fastapi import Depends, HTTPException

from shared.auth import CurrentUser, get_current_user
from shared.config import get_settings

_redis: redis.Redis | None = None


def get_redis() -> redis.Redis:
    global _redis
    if _redis is None:
        _redis = redis.from_url(get_settings().redis_url, decode_responses=True)
    return _redis


def rate_limit_for_user(bucket: str, limit: int, window_seconds: int):
    """Dependency factory returning the authenticated user, 429ing once they
    exceed `limit` calls to `bucket` within the current `window_seconds`
    window. Use in place of a bare `Depends(get_current_user)` wherever the
    spec calls out a submission cap (e.g. 20 reports/day, 10 votes/day,
    30 uploads/hour)."""

    async def _dependency(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        window = int(time.time() // window_seconds)
        key = f"ratelimit:{bucket}:{user.id}:{window}"
        r = get_redis()
        count = await r.incr(key)
        if count == 1:
            await r.expire(key, window_seconds)
        if count > limit:
            raise HTTPException(status_code=429, detail="Rate limit exceeded, try again later")
        return user

    return _dependency
