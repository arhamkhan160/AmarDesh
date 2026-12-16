"""§10.6 — nightly recomputation of both citizen and business leaderboards,
all three period_types at once, plus the top-3 notification (§11)."""

from datetime import date, datetime, timedelta, timezone
from typing import Optional

import asyncpg

from app.repositories import leaderboard_repo
from app.services.notification_client import notify

PERIODS = ("weekly", "monthly", "all_time")
TOP_N_NOTIFY = 3


def _period_start(period_type: str, today: date) -> date:
    if period_type == "weekly":
        return today - timedelta(days=today.weekday())
    if period_type == "monthly":
        return today.replace(day=1)
    return date(1970, 1, 1)  # all_time: fixed sentinel so the unique constraint still applies


async def recompute_all(conn: asyncpg.Connection) -> None:
    today = datetime.now(timezone.utc).date()
    jurisdiction_ids = await leaderboard_repo.list_jurisdiction_ids(conn)

    for jurisdiction_id in jurisdiction_ids:
        for period_type in PERIODS:
            period_start = _period_start(period_type, today)
            since: Optional[datetime] = (
                None if period_type == "all_time" else datetime.combine(period_start, datetime.min.time())
            )

            citizen_scores = await leaderboard_repo.compute_citizen_scores(conn, jurisdiction_id, since)
            ranked_citizens = await leaderboard_repo.upsert_snapshot_batch(
                conn, jurisdiction_id, period_type, period_start, "citizen", citizen_scores
            )

            business_scores = await leaderboard_repo.compute_business_scores(conn, jurisdiction_id, since)
            ranked_businesses = await leaderboard_repo.upsert_snapshot_batch(
                conn, jurisdiction_id, period_type, period_start, "business", business_scores
            )

            if period_type in ("weekly", "monthly"):
                for entry in ranked_citizens[:TOP_N_NOTIFY]:
                    await notify(entry["subject_id"], "leaderboard_rank", payload={"rank": entry["rank"]})
                for entry in ranked_businesses[:TOP_N_NOTIFY]:
                    owner_id = await leaderboard_repo.get_business_owner_id(conn, entry["subject_id"])
                    if owner_id:
                        await notify(owner_id, "leaderboard_rank", payload={"rank": entry["rank"]})
