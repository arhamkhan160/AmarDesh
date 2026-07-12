"""In-process daily scheduler for §9.3's dispute-timeout check, §9.4's
bidding-window closure, and §9.5's nightly merit recomputation. No message
broker / external cron in this pass (§14)."""

import asyncio
import logging

from app.services import marketplace_service, merit_service, sponsorship_service
from shared.db import acquire

logger = logging.getLogger(__name__)

RUN_INTERVAL_SECONDS = 24 * 60 * 60


async def _run_forever() -> None:
    while True:
        try:
            async with acquire() as conn:
                await sponsorship_service.check_timeouts(conn)
                await marketplace_service.close_expired_bidding(conn)
                await merit_service.recompute_all(conn)
        except Exception:
            logger.exception("nightly business-service job failed")
        await asyncio.sleep(RUN_INTERVAL_SECONDS)


def start_background_job() -> asyncio.Task:
    return asyncio.create_task(_run_forever())
