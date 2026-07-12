from typing import Optional
from uuid import UUID

import asyncpg


async def create_campaign(
    conn: asyncpg.Connection,
    business_id: UUID,
    title: str,
    creative_text: Optional[str],
    creative_media_url: Optional[str],
    target_jurisdiction_id: Optional[UUID],
    budget_per_day: float,
    starts_at,
    ends_at,
) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        insert into ad_campaigns
            (business_id, title, creative_text, creative_media_url, target_jurisdiction_id, budget_per_day, starts_at, ends_at)
        values ($1, $2, $3, $4, $5, $6, $7, $8)
        returning *
        """,
        business_id,
        title,
        creative_text,
        creative_media_url,
        target_jurisdiction_id,
        budget_per_day,
        starts_at,
        ends_at,
    )


async def get_campaign(conn: asyncpg.Connection, campaign_id: UUID) -> Optional[asyncpg.Record]:
    return await conn.fetchrow("select * from ad_campaigns where id = $1", campaign_id)


async def set_campaign_status(conn: asyncpg.Connection, campaign_id: UUID, status: str) -> asyncpg.Record:
    return await conn.fetchrow(
        "update ad_campaigns set status = $2 where id = $1 returning *", campaign_id, status
    )


async def list_active_for_jurisdiction(conn: asyncpg.Connection, jurisdiction_id: Optional[UUID]) -> list[asyncpg.Record]:
    return await conn.fetch(
        """
        select c.*, coalesce(m.merit_count, 0) as merit_count
        from ad_campaigns c
        left join (
            select business_id, count(*) as merit_count
            from business_merits
            where expires_at is null or expires_at > now()
            group by business_id
        ) m on m.business_id = c.business_id
        where c.status = 'active'
          and (c.target_jurisdiction_id = $1 or c.target_jurisdiction_id is null or $1 is null)
          and (c.starts_at is null or c.starts_at <= now())
          and (c.ends_at is null or c.ends_at >= now())
        """,
        jurisdiction_id,
    )


async def record_impression(conn: asyncpg.Connection, campaign_id: UUID, user_id: Optional[UUID], clicked: bool) -> None:
    await conn.execute(
        "insert into ad_impressions (campaign_id, user_id, clicked) values ($1, $2, $3)",
        campaign_id,
        user_id,
        clicked,
    )


async def increment_spend(conn: asyncpg.Connection, campaign_id: UUID, amount: float) -> None:
    await conn.execute("update ad_campaigns set spent_total = spent_total + $2 where id = $1", campaign_id, amount)
