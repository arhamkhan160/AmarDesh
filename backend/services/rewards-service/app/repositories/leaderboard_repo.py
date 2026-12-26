"""§4.4/§10.6 — leaderboard_snapshots. Citizen scoring reads issues-service's
tables directly; business scoring reads business-service's
`v_business_impact_summary` view (§4.6) — the same cross-service-read-via-
view pattern analytics-service already uses, not a new precedent."""

from datetime import date, datetime
from typing import Optional
from uuid import UUID

import asyncpg


async def list_jurisdiction_ids(conn: asyncpg.Connection) -> list[UUID]:
    rows = await conn.fetch("select id from jurisdictions")
    return [r["id"] for r in rows]


async def compute_citizen_scores(
    conn: asyncpg.Connection, jurisdiction_id: UUID, since: Optional[datetime]
) -> list[dict]:
    report_query = """
        select
          reporter_id as subject_id,
          count(*) filter (
            where status in ('verified','assigned','in_progress','resolved','reopened')
          ) as verified_count,
          count(*) filter (where status = 'resolved') as resolved_count
        from issues
        where jurisdiction_id = $1 and ($2::timestamptz is null or created_at >= $2)
        group by reporter_id
    """
    report_rows = await conn.fetch(report_query, jurisdiction_id, since)

    vote_query = """
        select v.user_id as subject_id, count(*) as votes_cast
        from issue_votes v
        join issues i on i.id = v.issue_id
        where i.jurisdiction_id = $1 and ($2::timestamptz is null or v.created_at >= $2)
        group by v.user_id
    """
    vote_rows = await conn.fetch(vote_query, jurisdiction_id, since)

    scores: dict[UUID, dict] = {}
    for r in report_rows:
        entry = scores.setdefault(r["subject_id"], {"verified_reports": 0, "resolved_reports": 0, "votes_cast": 0})
        entry["verified_reports"] = r["verified_count"]
        entry["resolved_reports"] = r["resolved_count"]
    for r in vote_rows:
        entry = scores.setdefault(r["subject_id"], {"verified_reports": 0, "resolved_reports": 0, "votes_cast": 0})
        entry["votes_cast"] = r["votes_cast"]

    return [
        {
            "subject_id": subject_id,
            # §10.6 citizen score
            "score": s["verified_reports"] * 10 + s["resolved_reports"] * 20 + s["votes_cast"] * 1,
            "breakdown": s,
        }
        for subject_id, s in scores.items()
    ]


async def compute_business_scores(
    conn: asyncpg.Connection, jurisdiction_id: UUID, since: Optional[datetime]
) -> list[dict]:
    # v_business_impact_summary (§4.6) is all-time by construction; period
    # scoping for weekly/monthly business leaderboards is a known simplification
    # here (all_time is exact, weekly/monthly reuse the same all-time totals).
    rows = await conn.fetch("select * from v_business_impact_summary where jurisdiction_id = $1", jurisdiction_id)
    result = []
    for r in rows:
        avg_rating = float(r["avg_rating"] or 0)
        breakdown = {
            "total_sponsorship_released": float(r["total_sponsorship_released"]),
            "issues_sponsored": r["issues_sponsored"],
            "marketplace_jobs_completed": r["marketplace_jobs_completed"],
            "avg_rating": avg_rating,
        }
        score = (
            breakdown["total_sponsorship_released"] * 0.01
            + breakdown["issues_sponsored"] * 15
            + breakdown["marketplace_jobs_completed"] * 10
            + avg_rating * 5
        )
        result.append({"subject_id": r["business_id"], "score": score, "breakdown": breakdown})
    return result


async def upsert_snapshot_batch(
    conn: asyncpg.Connection,
    jurisdiction_id: UUID,
    period_type: str,
    period_start: date,
    subject_type: str,
    scores: list[dict],
) -> list[dict]:
    ranked = sorted(scores, key=lambda s: s["score"], reverse=True)
    async with conn.transaction():
        for rank, entry in enumerate(ranked, start=1):
            await conn.execute(
                """
                insert into leaderboard_snapshots
                    (jurisdiction_id, period_type, period_start, subject_type, subject_id, rank, score, score_breakdown)
                values ($1, $2, $3, $4, $5, $6, $7, $8)
                on conflict (jurisdiction_id, period_type, period_start, subject_type, subject_id)
                do update set rank = excluded.rank, score = excluded.score,
                              score_breakdown = excluded.score_breakdown, computed_at = now()
                """,
                jurisdiction_id,
                period_type,
                period_start,
                subject_type,
                entry["subject_id"],
                rank,
                entry["score"],
                entry["breakdown"],
            )
            entry["rank"] = rank
    return ranked


async def list_snapshots(
    conn: asyncpg.Connection,
    jurisdiction_id: Optional[UUID],
    period_type: Optional[str],
    subject_type: Optional[str],
) -> list[asyncpg.Record]:
    # Past weeks and months stay in the table; the board is the current one.
    clauses = [
        """period_start = (
            select max(l.period_start) from leaderboard_snapshots l
            where l.jurisdiction_id = s.jurisdiction_id and l.period_type = s.period_type
              and l.subject_type = s.subject_type
        )"""
    ]
    params: list = []

    def add(clause: str, value) -> None:
        params.append(value)
        clauses.append(clause.format(n=len(params)))

    if jurisdiction_id:
        add("jurisdiction_id = ${n}", jurisdiction_id)
    if period_type:
        add("period_type = ${n}", period_type)
    if subject_type:
        add("subject_type = ${n}", subject_type)

    where_sql = " and ".join(clauses)
    return await conn.fetch(
        f"select * from leaderboard_snapshots s where {where_sql} order by rank asc", *params
    )


async def get_business_owner_id(conn: asyncpg.Connection, business_id: UUID) -> Optional[UUID]:
    row = await conn.fetchrow("select owner_id from businesses where id = $1", business_id)
    return row["owner_id"] if row else None
