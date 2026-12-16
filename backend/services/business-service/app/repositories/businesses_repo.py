from typing import Optional
from uuid import UUID

import asyncpg


async def create(
    conn: asyncpg.Connection,
    owner_id: UUID,
    name: str,
    category: Optional[str],
    description: Optional[str],
    logo_url: Optional[str],
    jurisdiction_id: Optional[UUID],
) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        insert into businesses (owner_id, name, category, description, logo_url, jurisdiction_id)
        values ($1, $2, $3, $4, $5, $6)
        returning *
        """,
        owner_id,
        name,
        category,
        description,
        logo_url,
        jurisdiction_id,
    )


async def get(conn: asyncpg.Connection, business_id: UUID) -> Optional[asyncpg.Record]:
    return await conn.fetchrow("select * from businesses where id = $1", business_id)


async def set_verification(conn: asyncpg.Connection, business_id: UUID, status: str) -> asyncpg.Record:
    return await conn.fetchrow(
        "update businesses set verification_status = $2, updated_at = now() where id = $1 returning *",
        business_id,
        status,
    )


async def get_review_summary(conn: asyncpg.Connection, business_id: UUID) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        select round(avg(rating)::numeric, 2) as avg_rating, count(*) as review_count
        from business_reviews where business_id = $1
        """,
        business_id,
    )


async def list_active_merits(conn: asyncpg.Connection, business_id: UUID) -> list[asyncpg.Record]:
    return await conn.fetch(
        "select * from business_merits where business_id = $1 and (expires_at is null or expires_at > now())",
        business_id,
    )
