"""§9.6 — Business Reviews."""

from typing import Optional
from uuid import UUID

import asyncpg
from fastapi import HTTPException

from app.repositories import reviews_repo


async def create_review(
    conn: asyncpg.Connection,
    business_id: UUID,
    citizen_id: UUID,
    rating: int,
    comment: Optional[str],
    related_sponsorship_id: Optional[UUID],
    related_lead_id: Optional[UUID],
) -> asyncpg.Record:
    if related_sponsorship_id is None and related_lead_id is None:
        raise HTTPException(status_code=422, detail="related_sponsorship_id or related_lead_id is required")
    if not (1 <= rating <= 5):
        raise HTTPException(status_code=422, detail="rating must be between 1 and 5")

    had_interaction = await reviews_repo.citizen_had_interaction(
        conn, business_id, citizen_id, related_sponsorship_id, related_lead_id
    )
    if not had_interaction:
        raise HTTPException(status_code=403, detail="You may only review a business you had a real interaction with")

    if await reviews_repo.already_reviewed(conn, business_id, citizen_id, related_sponsorship_id, related_lead_id):
        raise HTTPException(status_code=409, detail="You have already reviewed this")

    return await reviews_repo.create(
        conn, business_id, citizen_id, related_sponsorship_id, related_lead_id, rating, comment
    )
