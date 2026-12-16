"""In-process daily scheduler for the §10.5/§10.6 nightly jobs. No message
broker or external cron in this pass (§14 explicitly defers that) — a
simple asyncio background task is enough at pilot scale, matching
issues-service's own synchronous-call posture elsewhere in the spec."""

import asyncio
import logging

from app.services import leaderboard_service, redemption_service
from shared.db import acquire

logger = logging.getLogger(__name__)

RUN_INTERVAL_SECONDS = 24 * 60 * 60


async def _run_forever() -> None:
    while True:
        try:
            async with acquire() as conn:
                await leaderboard_service.recompute_all(conn)
                await redemption_service.expire_stale_redemptions(conn)
        except Exception:
            logger.exception("nightly rewards job failed")
        await asyncio.sleep(RUN_INTERVAL_SECONDS)


def start_background_job() -> asyncio.Task:
    return asyncio.create_task(_run_forever())
