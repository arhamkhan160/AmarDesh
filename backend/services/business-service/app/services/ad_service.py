"""§9.2 tier gating + §9.5 merit-based ad ranking."""

from typing import Optional
from uuid import UUID

import asyncpg
from fastapi import HTTPException

from app.repositories import ads_repo, businesses_repo

MERIT_BONUS_PER_BADGE = 0.10  # [tunable] §9.5
MERIT_MULTIPLIER_CAP = 1.5
# [tunable, unspecified per §14] exact CPC/CPM rate is an explicit non-goal;
# this is a placeholder so spend accrual is exercisable end-to-end.
CLICK_COST = 5.0

ALLOWED_CAMPAIGN_TRANSITIONS: dict[str, set[str]] = {
    "draft": {"active"},
    "active": {"paused", "completed"},
    "paused": {"active", "completed"},
    "completed": set(),
}


async def create_campaign(conn: asyncpg.Connection, business_id: UUID, payload) -> asyncpg.Record:
    business = await businesses_repo.get(conn, business_id)
    if business is None or business["verification_status"] != "verified":
        raise HTTPException(status_code=403, detail="Only a verified business may run ad campaigns")
    if business["tier"] == "free":
        raise HTTPException(status_code=403, detail="Ad campaigns require Growth or Enterprise tier (§9.2)")
    if business["tier"] == "growth" and payload.target_jurisdiction_id is None:
        raise HTTPException(status_code=422, detail="Growth-tier campaigns must target a single jurisdiction (§9.2)")

    return await ads_repo.create_campaign(
        conn,
        business_id,
        payload.title,
        payload.creative_text,
        payload.creative_media_url,
        payload.target_jurisdiction_id,
        payload.budget_per_day,
        payload.starts_at,
        payload.ends_at,
    )


async def update_campaign_status(
    conn: asyncpg.Connection, campaign_id: UUID, business_id: UUID, new_status: str
) -> asyncpg.Record:
    campaign = await ads_repo.get_campaign(conn, campaign_id)
    if campaign is None or campaign["business_id"] != business_id:
        raise HTTPException(status_code=404, detail="Campaign not found")
    if new_status not in ALLOWED_CAMPAIGN_TRANSITIONS.get(campaign["status"], set()):
        raise HTTPException(status_code=409, detail=f"Invalid transition: {campaign['status']} -> {new_status}")

    return await ads_repo.set_campaign_status(conn, campaign_id, new_status)


async def list_active_ranked(conn: asyncpg.Connection, jurisdiction_id: Optional[UUID]) -> list[dict]:
    """§9.5 ad-serving call: effective_rank_score = budget_per_day * merit_multiplier."""
    rows = await ads_repo.list_active_for_jurisdiction(conn, jurisdiction_id)
    ranked = []
    for r in rows:
        multiplier = min(1 + MERIT_BONUS_PER_BADGE * r["merit_count"], MERIT_MULTIPLIER_CAP)
        entry = dict(r)
        entry["effective_rank_score"] = float(r["budget_per_day"]) * multiplier
        ranked.append(entry)
    ranked.sort(key=lambda e: e["effective_rank_score"], reverse=True)
    return ranked


async def record_impression(conn: asyncpg.Connection, campaign_id: UUID, user_id: Optional[UUID], clicked: bool) -> None:
    campaign = await ads_repo.get_campaign(conn, campaign_id)
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campaign not found")

    await ads_repo.record_impression(conn, campaign_id, user_id, clicked)
    if clicked:
        await ads_repo.increment_spend(conn, campaign_id, CLICK_COST)
