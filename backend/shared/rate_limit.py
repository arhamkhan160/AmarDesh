"""Postgres-backed fixed-window rate limiting (§13 — per-account submission caps).

Uses the rate_limits table (migrations/007_rate_limits.sql), so no Redis is needed.
"""

import time

from fastapi import Depends, HTTPException

from shared.auth import CurrentUser, get_current_user
from shared.db import acquire

# Atomic under concurrency: ON CONFLICT DO UPDATE locks the row.
_HIT = """
insert into rate_limits (bucket, user_id, window_id, count) values ($1, $2, $3, 1)
on conflict (bucket, user_id) do update set
  count = case when rate_limits.window_id = excluded.window_id then rate_limits.count + 1 else 1 end,
  window_id = excluded.window_id
returning count
"""


async def hit(bucket: str, user_id: str, window_seconds: int) -> int:
    """Count one call for this user in the current window; return the window's total."""
    async with acquire() as conn:
        return await conn.fetchval(_HIT, bucket, user_id, int(time.time() // window_seconds))


def rate_limit_for_user(bucket: str, limit: int, window_seconds: int):
    """Dependency factory returning the authenticated user, 429ing once they
    exceed `limit` calls to `bucket` within the current `window_seconds`
    window. Use in place of a bare `Depends(get_current_user)` wherever the
    spec calls out a submission cap (e.g. 20 reports/day, 10 votes/day,
    30 uploads/hour)."""

    async def _dependency(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if await hit(bucket, str(user.id), window_seconds) > limit:
            raise HTTPException(status_code=429, detail="Rate limit exceeded, try again later")
        return user

    return _dependency
