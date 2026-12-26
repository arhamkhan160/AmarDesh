"""§9.5 — merit computation queries. Each function answers one row of the
merit rules table; merit_service.py orchestrates awarding/expiring them."""

from datetime import datetime
from typing import Optional
from uuid import UUID

import asyncpg


async def list_verified_business_ids(conn: asyncpg.Connection) -> list[UUID]:
    rows = await conn.fetch("select id from businesses where verification_status = 'verified'")
    return [r["id"] for r in rows]


async def top_sponsor_this_month(conn: asyncpg.Connection, jurisdiction_id: UUID, month_start: datetime) -> Optional[UUID]:
    row = await conn.fetchrow(
        """
        select s.business_id, sum(s.amount) as total
        from sponsorships s
        join businesses b on b.id = s.business_id
        where b.jurisdiction_id = $1 and s.status = 'released' and s.updated_at >= $2
        group by s.business_id
        order by total desc
        limit 1
        """,
        jurisdiction_id,
        month_start,
    )
    return row["business_id"] if row else None


async def community_choice_qualifies(conn: asyncpg.Connection, business_id: UUID) -> bool:
    row = await conn.fetchrow(
        """
        select avg(rating) as avg_rating, count(*) as n
        from business_reviews where business_id = $1
        """,
        business_id,
    )
    return bool(row and row["n"] >= 10 and row["avg_rating"] is not None and float(row["avg_rating"]) >= 4.5)


async def eco_friendly_qualifies(conn: asyncpg.Connection, business_id: UUID) -> bool:
    row = await conn.fetchrow(
        """
        select
          (select count(*) from sponsorships s
             join issues i on i.id = s.issue_id
             join issue_categories c on c.id = i.category_id
             where s.business_id = $1 and s.status = 'released'
               and c.slug in ('garbage', 'water_leak', 'drainage_waterlogging')
          ) +
          (select count(*) from marketplace_leads l
             join marketplace_bids mb on mb.id = l.assigned_bid_id
             join issues i on i.id = l.issue_id
             join issue_categories c on c.id = i.category_id
             where mb.business_id = $1 and l.status = 'completed'
               and c.slug in ('garbage', 'water_leak', 'drainage_waterlogging')
          ) as eco_count
        """,
        business_id,
    )
    return bool(row and row["eco_count"] >= 5)


async def area_champion_business_id(conn: asyncpg.Connection, jurisdiction_id: UUID) -> Optional[UUID]:
    row = await conn.fetchrow(
        """
        select subject_id from leaderboard_snapshots
        where jurisdiction_id = $1 and subject_type = 'business' and period_type = 'all_time' and rank = 1
        """,
        jurisdiction_id,
    )
    return row["subject_id"] if row else None


async def upsert_merit(
    conn: asyncpg.Connection, business_id: UUID, merit_type: str, expires_at, metadata: dict
) -> bool:
    """Returns True if this is a newly-awarded merit (not previously held),
    for the merit_awarded notification (§11)."""
    held = await conn.fetchval(
        """
        update business_merits set metadata = $3
        where id = (
            select id from business_merits
            where business_id = $1 and merit_type = $2 and (expires_at is null or expires_at > now()) limit 1
        )
        returning id
        """,
        business_id,
        merit_type,
        metadata,
    )
    if held is not None:
        return False
    await conn.execute(
        """
        insert into business_merits (business_id, merit_type, expires_at, metadata)
        values ($1, $2, $3, $4)
        on conflict do nothing
        """,
        business_id,
        merit_type,
        expires_at,
        metadata,
    )
    return True
