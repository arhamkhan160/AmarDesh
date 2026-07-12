"""§9.5 — nightly merit recomputation. `verified` is awarded immediately on
KYC approval (kyc_service.py, not here); the other five badges are
recomputed each night against real activity."""

from datetime import datetime, timezone
from uuid import UUID

import asyncpg

from app.repositories import businesses_repo, marketplace_repo, merits_repo
from app.services.notification_client import notify

# [tunable] §9.5's own threshold for fast_responder.
FAST_RESPONDER_MAX_HOURS = 24


def _month_start(today: datetime) -> datetime:
    return today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def _month_end(month_start: datetime) -> datetime:
    if month_start.month == 12:
        return month_start.replace(year=month_start.year + 1, month=1)
    return month_start.replace(month=month_start.month + 1)


async def _notify_owner(conn: asyncpg.Connection, business_id: UUID) -> None:
    business = await businesses_repo.get(conn, business_id)
    if business:
        await notify(business["owner_id"], "merit_awarded", channel="email")


async def recompute_all(conn: asyncpg.Connection) -> None:
    now = datetime.now(timezone.utc)
    month_start = _month_start(now)
    month_end = _month_end(month_start)

    jurisdiction_rows = await conn.fetch(
        "select distinct jurisdiction_id from businesses where jurisdiction_id is not null"
    )
    for row in jurisdiction_rows:
        jurisdiction_id = row["jurisdiction_id"]

        top_sponsor_id = await merits_repo.top_sponsor_this_month(conn, jurisdiction_id, month_start)
        if top_sponsor_id:
            is_new = await merits_repo.upsert_merit(
                conn,
                top_sponsor_id,
                "top_sponsor",
                month_end,
                {"period": month_start.strftime("%Y-%m"), "jurisdiction_id": str(jurisdiction_id)},
            )
            if is_new:
                await _notify_owner(conn, top_sponsor_id)

        area_champion_id = await merits_repo.area_champion_business_id(conn, jurisdiction_id)
        if area_champion_id:
            is_new = await merits_repo.upsert_merit(
                conn, area_champion_id, "area_champion", None, {"jurisdiction_id": str(jurisdiction_id)}
            )
            if is_new:
                await _notify_owner(conn, area_champion_id)

    for business_id in await merits_repo.list_verified_business_ids(conn):
        avg_hours = await marketplace_repo.avg_time_to_accept_hours(conn, business_id)
        if avg_hours is not None and avg_hours < FAST_RESPONDER_MAX_HOURS:
            is_new = await merits_repo.upsert_merit(conn, business_id, "fast_responder", None, {"avg_hours": avg_hours})
            if is_new:
                await _notify_owner(conn, business_id)

        if await merits_repo.community_choice_qualifies(conn, business_id):
            is_new = await merits_repo.upsert_merit(conn, business_id, "community_choice", None, {})
            if is_new:
                await _notify_owner(conn, business_id)

        if await merits_repo.eco_friendly_qualifies(conn, business_id):
            is_new = await merits_repo.upsert_merit(conn, business_id, "eco_friendly", None, {})
            if is_new:
                await _notify_owner(conn, business_id)
