from typing import Optional
from uuid import UUID

import asyncpg

# [tunable] §9.3: no verification within this window -> disputed automatically.
DISPUTE_TIMEOUT_DAYS = 30


async def create(conn: asyncpg.Connection, business_id: UUID, issue_id: UUID, amount: float) -> asyncpg.Record:
    return await conn.fetchrow(
        "insert into sponsorships (business_id, issue_id, amount) values ($1, $2, $3) returning *",
        business_id,
        issue_id,
        amount,
    )


async def get(conn: asyncpg.Connection, sponsorship_id: UUID) -> Optional[asyncpg.Record]:
    return await conn.fetchrow("select * from sponsorships where id = $1", sponsorship_id)


async def set_escrowed(
    conn: asyncpg.Connection, sponsorship_id: UUID, payment_gateway: str, payment_reference: str
) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        update sponsorships set status = 'escrowed', payment_gateway = $2, payment_reference = $3, updated_at = now()
        where id = $1 returning *
        """,
        sponsorship_id,
        payment_gateway,
        payment_reference,
    )


async def set_work_verified(
    conn: asyncpg.Connection, sponsorship_id: UUID, proof_media_url: str, verified_by: UUID
) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        update sponsorships set status = 'work_verified', proof_media_url = $2, verified_by = $3, updated_at = now()
        where id = $1 returning *
        """,
        sponsorship_id,
        proof_media_url,
        verified_by,
    )


async def set_released(conn: asyncpg.Connection, sponsorship_id: UUID, disbursement_reference: str) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        update sponsorships set status = 'released', disbursement_reference = $2, updated_at = now()
        where id = $1 returning *
        """,
        sponsorship_id,
        disbursement_reference,
    )


async def set_disputed(conn: asyncpg.Connection, sponsorship_id: UUID) -> asyncpg.Record:
    return await conn.fetchrow(
        "update sponsorships set status = 'disputed', updated_at = now() where id = $1 returning *", sponsorship_id
    )


async def set_refunded(conn: asyncpg.Connection, sponsorship_id: UUID) -> asyncpg.Record:
    return await conn.fetchrow(
        "update sponsorships set status = 'refunded', updated_at = now() where id = $1 returning *", sponsorship_id
    )


async def list_timed_out(conn: asyncpg.Connection) -> list[asyncpg.Record]:
    return await conn.fetch(
        f"""
        select * from sponsorships
        where status = 'escrowed' and updated_at < now() - interval '{DISPUTE_TIMEOUT_DAYS} days'
        """
    )


async def sum_released_by_business_since(conn: asyncpg.Connection, since) -> list[asyncpg.Record]:
    return await conn.fetch(
        """
        select business_id, sum(amount) as total
        from sponsorships
        where status = 'released' and updated_at >= $1
        group by business_id
        """,
        since,
    )
