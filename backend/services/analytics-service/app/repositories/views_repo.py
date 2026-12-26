"""§4.6 — analytics-service owns no tables of its own; it reads across the
others through views, so aggregation logic lives in exactly one place."""

from typing import Optional
from uuid import UUID

import asyncpg


async def get_area_kpis(conn: asyncpg.Connection, jurisdiction_id: Optional[UUID]) -> list[asyncpg.Record]:
    if jurisdiction_id:
        return await conn.fetch("select * from v_area_kpis where jurisdiction_id = $1", jurisdiction_id)
    return await conn.fetch("select * from v_area_kpis order by jurisdiction_name")


async def get_business_impact(conn: asyncpg.Connection, jurisdiction_id: Optional[UUID]) -> list[asyncpg.Record]:
    if jurisdiction_id:
        return await conn.fetch(
            "select * from v_business_impact_summary where jurisdiction_id = $1 order by total_sponsorship_released desc",
            jurisdiction_id,
        )
    return await conn.fetch("select * from v_business_impact_summary order by total_sponsorship_released desc")


async def get_city_growth(conn: asyncpg.Connection, jurisdiction_id: Optional[UUID], days: int) -> list[asyncpg.Record]:
    """§12.6/§14: the exact metric set for city-growth is explicitly left
    open by the spec — this is a reasonable starting rollup (daily issue
    volume + resolution + sponsorship dollars per jurisdiction), not a
    contractual final shape."""
    return await conn.fetch(
        """
        with days as (
            select generate_series(current_date - $2::int + 1, current_date, interval '1 day')::date as day
        ),
        jur as (
            select id as jurisdiction_id from jurisdictions
            where $1::uuid is null or id = $1
        )
        select
            d.day::text as day,
            j.jurisdiction_id,
            count(distinct i.id) filter (where i.created_at::date = d.day) as issues_created,
            count(distinct i.id) filter (where i.status = 'resolved' and i.updated_at::date = d.day) as issues_resolved,
            coalesce(sum(s.amount) filter (where s.status = 'released' and s.updated_at::date = d.day), 0) as sponsorship_released
        from days d
        cross join jur j
        left join issues i on i.jurisdiction_id = j.jurisdiction_id
        left join sponsorships s on s.issue_id = i.id
        group by d.day, j.jurisdiction_id
        order by d.day, j.jurisdiction_id
        """,
        jurisdiction_id,
        days,
    )
