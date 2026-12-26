from typing import Optional
from uuid import UUID

import asyncpg


async def create(
    conn: asyncpg.Connection,
    business_id: UUID,
    citizen_id: UUID,
    related_sponsorship_id: Optional[UUID],
    related_lead_id: Optional[UUID],
    rating: int,
    comment: Optional[str],
) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        insert into business_reviews (business_id, citizen_id, related_sponsorship_id, related_lead_id, rating, comment)
        values ($1, $2, $3, $4, $5, $6)
        returning *
        """,
        business_id,
        citizen_id,
        related_sponsorship_id,
        related_lead_id,
        rating,
        comment,
    )


async def citizen_had_interaction(
    conn: asyncpg.Connection,
    business_id: UUID,
    citizen_id: UUID,
    related_sponsorship_id: Optional[UUID],
    related_lead_id: Optional[UUID],
) -> bool:
    """§9.6: a review may only reference an interaction the citizen actually
    had — the reporter on the issue the sponsorship/lead is tied to."""
    if related_sponsorship_id:
        row = await conn.fetchrow(
            """
            select 1 from sponsorships s
            join issues i on i.id = s.issue_id
            where s.id = $1 and i.reporter_id = $2 and s.business_id = $3
            """,
            related_sponsorship_id,
            citizen_id,
            business_id,
        )
        return row is not None
    if related_lead_id:
        row = await conn.fetchrow(
            """
            select 1 from marketplace_leads l
            join issues i on i.id = l.issue_id
            join marketplace_bids b on b.id = l.assigned_bid_id
            where l.id = $1 and i.reporter_id = $2 and b.business_id = $3
            """,
            related_lead_id,
            citizen_id,
            business_id,
        )
        return row is not None
    return False


async def already_reviewed(
    conn: asyncpg.Connection,
    business_id: UUID,
    citizen_id: UUID,
    related_sponsorship_id: Optional[UUID],
    related_lead_id: Optional[UUID],
) -> bool:
    # The table's unique constraint can't catch this: one of the two links is always NULL.
    return await conn.fetchval(
        """
        select exists(
            select 1 from business_reviews
            where business_id = $1 and citizen_id = $2
              and related_sponsorship_id is not distinct from $3 and related_lead_id is not distinct from $4
        )
        """,
        business_id,
        citizen_id,
        related_sponsorship_id,
        related_lead_id,
    )
