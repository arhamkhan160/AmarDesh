from typing import Any, Optional
from uuid import UUID

import asyncpg


async def create_issue(
    conn: asyncpg.Connection,
    *,
    reporter_id: UUID,
    category_id: UUID,
    structured_data: dict[str, Any],
    description: Optional[str],
    latitude: float,
    longitude: float,
    is_anonymous: bool,
) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        insert into issues (reporter_id, category_id, structured_data, description,
                             latitude, longitude, is_anonymous, status)
        values ($1, $2, $3, $4, $5, $6, $7, 'submitted')
        returning *
        """,
        reporter_id,
        category_id,
        structured_data,
        description,
        latitude,
        longitude,
        is_anonymous,
    )


async def get_issue(conn: asyncpg.Connection, issue_id: UUID) -> Optional[asyncpg.Record]:
    return await conn.fetchrow("select * from issues where id = $1 and deleted_at is null", issue_id)


async def list_issues(
    conn: asyncpg.Connection,
    *,
    jurisdiction_id: Optional[UUID],
    status: Optional[str],
    category_id: Optional[UUID],
    assigned_authority_id: Optional[UUID],
    viewer_id: Optional[UUID],
    viewer_role: str,
    limit: int = 50,
    offset: int = 0,
) -> list[asyncpg.Record]:
    clauses = ["deleted_at is null"]
    params: list[Any] = []

    def add(clause: str, value: Any) -> None:
        params.append(value)
        clauses.append(clause.format(n=len(params)))

    if jurisdiction_id:
        add("jurisdiction_id = ${n}", jurisdiction_id)
    if status:
        add("status = ${n}", status)
    if category_id:
        add("category_id = ${n}", category_id)
    if assigned_authority_id:
        add("assigned_authority_id = ${n}", assigned_authority_id)

    # Public transparency: citizens see verified+ issues plus their own
    # regardless of status; authorities default-scoped to their own
    # jurisdiction (§12.1) is enforced by the caller passing jurisdiction_id.
    if viewer_role == "citizen" and viewer_id:
        add(
            "(status not in ('submitted', 'ai_processing', 'pending_review') or reporter_id = ${n})",
            viewer_id,
        )

    where_sql = " and ".join(clauses)
    params.extend([limit, offset])
    query = f"""
        select * from issues
        where {where_sql}
        order by created_at desc
        limit ${len(params) - 1} offset ${len(params)}
    """
    return await conn.fetch(query, *params)


async def set_jurisdiction(conn: asyncpg.Connection, issue_id: UUID, jurisdiction_id: Optional[UUID]) -> None:
    await conn.execute("update issues set jurisdiction_id = $2 where id = $1", issue_id, jurisdiction_id)


async def set_ai_result(
    conn: asyncpg.Connection, issue_id: UUID, severity_score: Optional[float], ai_confidence: Optional[float]
) -> None:
    await conn.execute(
        "update issues set severity_score = $2, ai_confidence = $3 where id = $1",
        issue_id,
        severity_score,
        ai_confidence,
    )


async def set_category(conn: asyncpg.Connection, issue_id: UUID, category_id: UUID) -> None:
    await conn.execute("update issues set category_id = $2 where id = $1", issue_id, category_id)


async def set_duplicate_of(conn: asyncpg.Connection, issue_id: UUID, original_issue_id: UUID) -> None:
    await conn.execute(
        "update issues set duplicate_of_issue_id = $2 where id = $1", issue_id, original_issue_id
    )


async def set_sla_due_at(conn: asyncpg.Connection, issue_id: UUID, sla_due_at) -> None:
    await conn.execute("update issues set sla_due_at = $2 where id = $1", issue_id, sla_due_at)


async def assign_authority(conn: asyncpg.Connection, issue_id: UUID, authority_id: UUID) -> None:
    await conn.execute(
        "update issues set assigned_authority_id = $2 where id = $1", issue_id, authority_id
    )


async def change_status(
    conn: asyncpg.Connection,
    issue_id: UUID,
    from_status: Optional[str],
    to_status: str,
    changed_by: Optional[UUID],
    note: Optional[str] = None,
) -> None:
    """Writes the new status and the audit-trail row (§13's audit-log
    requirement) atomically."""
    async with conn.transaction():
        await conn.execute("update issues set status = $2 where id = $1", issue_id, to_status)
        await conn.execute(
            """
            insert into issue_status_history (issue_id, from_status, to_status, changed_by, note)
            values ($1, $2, $3, $4, $5)
            """,
            issue_id,
            from_status,
            to_status,
            changed_by,
            note,
        )


async def add_media(
    conn: asyncpg.Connection,
    issue_id: UUID,
    media_url: str,
    thumb_url: Optional[str],
) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        insert into issue_media (issue_id, media_url, thumb_url, media_type)
        values ($1, $2, $3, 'image')
        returning *
        """,
        issue_id,
        media_url,
        thumb_url,
    )


async def set_media_ai_fields(
    conn: asyncpg.Connection,
    media_id: UUID,
    *,
    phash: Optional[str],
    embedding: Optional[list[float]],
    fraud_score: Optional[float],
    fraud_flags: Optional[dict],
) -> None:
    await conn.execute(
        """
        update issue_media
        set phash = $2, embedding = $3, fraud_score = $4, fraud_flags = $5
        where id = $1
        """,
        media_id,
        phash,
        embedding,
        fraud_score,
        fraud_flags,
    )


async def add_vote(conn: asyncpg.Connection, issue_id: UUID, user_id: UUID, vote_type: str) -> bool:
    try:
        await conn.execute(
            "insert into issue_votes (issue_id, user_id, vote_type) values ($1, $2, $3)",
            issue_id,
            user_id,
            vote_type,
        )
        return True
    except asyncpg.UniqueViolationError:
        return False


async def count_upvotes(conn: asyncpg.Connection, issue_id: UUID) -> int:
    row = await conn.fetchrow(
        "select count(*) as n from issue_votes where issue_id = $1 and vote_type = 'up'", issue_id
    )
    return row["n"]


async def list_upvoter_ids(conn: asyncpg.Connection, issue_id: UUID) -> list[UUID]:
    rows = await conn.fetch(
        "select user_id from issue_votes where issue_id = $1 and vote_type = 'up'", issue_id
    )
    return [r["user_id"] for r in rows]


async def add_follow_up(
    conn: asyncpg.Connection, issue_id: UUID, created_by: UUID, media_url: Optional[str], note: Optional[str]
) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        insert into issue_follow_ups (issue_id, media_url, note, created_by)
        values ($1, $2, $3, $4)
        returning *
        """,
        issue_id,
        media_url,
        note,
        created_by,
    )


async def create_dispute(conn: asyncpg.Connection, issue_id: UUID, raised_by: UUID, reason: str) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        insert into issue_disputes (issue_id, raised_by, reason)
        values ($1, $2, $3)
        returning *
        """,
        issue_id,
        raised_by,
        reason,
    )


async def get_open_dispute(conn: asyncpg.Connection, issue_id: UUID) -> Optional[asyncpg.Record]:
    return await conn.fetchrow(
        "select * from issue_disputes where issue_id = $1 and status = 'open' order by created_at desc limit 1",
        issue_id,
    )


async def resolve_dispute(conn: asyncpg.Connection, dispute_id: UUID, status: str, resolved_by: UUID) -> None:
    await conn.execute(
        """
        update issue_disputes
        set status = $2, resolved_by = $3, resolved_at = now()
        where id = $1
        """,
        dispute_id,
        status,
        resolved_by,
    )


async def has_prior_report_in_category(conn: asyncpg.Connection, reporter_id: UUID, category_id: UUID) -> bool:
    row = await conn.fetchrow(
        "select 1 from issues where reporter_id = $1 and category_id = $2 limit 1",
        reporter_id,
        category_id,
    )
    return row is not None
