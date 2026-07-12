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
            where s.id = $1 and i.reporter_id = $2
            """,
            related_sponsorship_id,
            citizen_id,
        )
        return row is not None
    if related_lead_id:
        row = await conn.fetchrow(
            """
            select 1 from marketplace_leads l
            join issues i on i.id = l.issue_id
            where l.id = $1 and i.reporter_id = $2
            """,
            related_lead_id,
            citizen_id,
        )
        return row is not None
    return False
