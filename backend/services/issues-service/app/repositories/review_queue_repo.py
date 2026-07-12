from typing import Optional
from uuid import UUID

import asyncpg


async def create(
    conn: asyncpg.Connection,
    issue_id: UUID,
    reason: str,
    ai_confidence: Optional[float],
    ai_suggested_category_id: Optional[UUID],
) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        insert into issue_review_queue (issue_id, reason, ai_confidence, ai_suggested_category_id)
        values ($1, $2, $3, $4)
        returning *
        """,
        issue_id,
        reason,
        ai_confidence,
        ai_suggested_category_id,
    )


async def get(conn: asyncpg.Connection, review_id: UUID) -> Optional[asyncpg.Record]:
    return await conn.fetchrow("select * from issue_review_queue where id = $1", review_id)


async def list_queue(
    conn: asyncpg.Connection,
    *,
    status: Optional[str],
    reason: Optional[str],
    jurisdiction_id: Optional[UUID],
) -> list[asyncpg.Record]:
    clauses = ["1=1"]
    params: list = []

    def add(clause: str, value) -> None:
        params.append(value)
        clauses.append(clause.format(n=len(params)))

    if status:
        add("q.status = ${n}", status)
    if reason:
        add("q.reason = ${n}", reason)
    if jurisdiction_id:
        add("i.jurisdiction_id = ${n}", jurisdiction_id)

    where_sql = " and ".join(clauses)
    query = f"""
        select q.* from issue_review_queue q
        join issues i on i.id = q.issue_id
        where {where_sql}
        order by q.created_at asc
    """
    return await conn.fetch(query, *params)


async def resolve(conn: asyncpg.Connection, review_id: UUID, status: str, reviewed_by: UUID) -> None:
    await conn.execute(
        """
        update issue_review_queue
        set status = $2, reviewed_by = $3, reviewed_at = now()
        where id = $1
        """,
        review_id,
        status,
        reviewed_by,
    )
