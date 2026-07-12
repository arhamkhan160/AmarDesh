from typing import Optional
from uuid import UUID

import asyncpg

# [tunable] §9.4 step 3: bidding window length.
BIDDING_WINDOW_DAYS = 5


async def create_lead(conn: asyncpg.Connection, issue_id: UUID) -> asyncpg.Record:
    return await conn.fetchrow(
        f"""
        insert into marketplace_leads (issue_id, bidding_closes_at)
        values ($1, now() + interval '{BIDDING_WINDOW_DAYS} days')
        returning *
        """,
        issue_id,
    )


async def get_lead_by_issue(conn: asyncpg.Connection, issue_id: UUID) -> Optional[asyncpg.Record]:
    return await conn.fetchrow("select * from marketplace_leads where issue_id = $1", issue_id)


async def get_lead(conn: asyncpg.Connection, lead_id: UUID) -> Optional[asyncpg.Record]:
    return await conn.fetchrow("select * from marketplace_leads where id = $1", lead_id)


async def list_leads(
    conn: asyncpg.Connection, status: Optional[str], jurisdiction_id: Optional[UUID]
) -> list[asyncpg.Record]:
    clauses = ["1=1"]
    params: list = []

    def add(clause: str, value) -> None:
        params.append(value)
        clauses.append(clause.format(n=len(params)))

    if status:
        add("l.status = ${n}", status)
    if jurisdiction_id:
        add("i.jurisdiction_id = ${n}", jurisdiction_id)

    where_sql = " and ".join(clauses)
    return await conn.fetch(
        f"""
        select l.* from marketplace_leads l
        join issues i on i.id = l.issue_id
        where {where_sql}
        order by l.created_at desc
        """,
        *params,
    )


async def close_bidding(conn: asyncpg.Connection, lead_id: UUID) -> None:
    await conn.execute("update marketplace_leads set status = 'bidding_closed' where id = $1", lead_id)


async def list_expired_open_leads(conn: asyncpg.Connection) -> list[asyncpg.Record]:
    return await conn.fetch(
        "select * from marketplace_leads where status = 'open' and bidding_closes_at < now()"
    )


async def create_bid(
    conn: asyncpg.Connection, lead_id: UUID, business_id: UUID, proposed_amount: float, eta_days: int, message: Optional[str]
) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        insert into marketplace_bids (lead_id, business_id, proposed_amount, eta_days, message)
        values ($1, $2, $3, $4, $5)
        returning *
        """,
        lead_id,
        business_id,
        proposed_amount,
        eta_days,
        message,
    )


async def get_bid(conn: asyncpg.Connection, bid_id: UUID) -> Optional[asyncpg.Record]:
    return await conn.fetchrow("select * from marketplace_bids where id = $1", bid_id)


async def list_bids_for_lead(conn: asyncpg.Connection, lead_id: UUID) -> list[asyncpg.Record]:
    return await conn.fetch("select * from marketplace_bids where lead_id = $1", lead_id)


async def accept_bid(conn: asyncpg.Connection, lead_id: UUID, bid_id: UUID) -> None:
    async with conn.transaction():
        await conn.execute("update marketplace_bids set status = 'accepted' where id = $1", bid_id)
        await conn.execute(
            "update marketplace_bids set status = 'rejected' where lead_id = $1 and id <> $2", lead_id, bid_id
        )
        await conn.execute(
            """
            update marketplace_leads
            set status = 'assigned', assigned_bid_id = $2, assigned_at = now()
            where id = $1
            """,
            lead_id,
            bid_id,
        )


async def set_lead_status(conn: asyncpg.Connection, lead_id: UUID, status: str) -> None:
    await conn.execute("update marketplace_leads set status = $2 where id = $1", lead_id, status)


async def create_commission(
    conn: asyncpg.Connection, lead_id: UUID, business_id: UUID, commission_amount: float
) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        insert into marketplace_commissions (lead_id, business_id, commission_amount)
        values ($1, $2, $3)
        returning *
        """,
        lead_id,
        business_id,
        commission_amount,
    )


async def get_commission(conn: asyncpg.Connection, commission_id: UUID) -> Optional[asyncpg.Record]:
    return await conn.fetchrow("select * from marketplace_commissions where id = $1", commission_id)


async def mark_commission_paid(conn: asyncpg.Connection, commission_id: UUID, payment_reference: str) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        update marketplace_commissions
        set payment_status = 'paid', payment_reference = $2, paid_at = now()
        where id = $1 returning *
        """,
        commission_id,
        payment_reference,
    )


async def count_completed_jobs_since(conn: asyncpg.Connection, business_id: UUID, since) -> int:
    row = await conn.fetchrow(
        """
        select count(*) as n from marketplace_leads l
        join marketplace_bids b on b.id = l.assigned_bid_id
        where b.business_id = $1 and l.status = 'completed' and l.created_at >= $2
        """,
        business_id,
        since,
    )
    return row["n"]


async def avg_time_to_accept_hours(conn: asyncpg.Connection, business_id: UUID, sample_size: int = 20) -> Optional[float]:
    """§9.5 fast_responder: avg time from bid submission to lead assignment,
    across a business's last `sample_size` accepted bids."""
    row = await conn.fetchrow(
        """
        select avg(extract(epoch from (l.assigned_at - b.created_at)) / 3600) as avg_hours
        from (
            select b.id, b.created_at, b.lead_id
            from marketplace_bids b
            where b.business_id = $1 and b.status = 'accepted'
            order by b.created_at desc
            limit $2
        ) b
        join marketplace_leads l on l.id = b.lead_id and l.assigned_at is not null
        """,
        business_id,
        sample_size,
    )
    return float(row["avg_hours"]) if row and row["avg_hours"] is not None else None
