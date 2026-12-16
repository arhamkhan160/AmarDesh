"""§4.4 — reward_rules/rewards_ledger + the points/tier columns on `profiles`
that rewards-service owns (§3), even though the table itself lives in the
shared schema."""

from typing import Optional
from uuid import UUID

import asyncpg


async def get_active_rule(conn: asyncpg.Connection, action_code: str) -> Optional[asyncpg.Record]:
    return await conn.fetchrow(
        "select * from reward_rules where action_code = $1 and is_active = true", action_code
    )


async def insert_ledger_entry(
    conn: asyncpg.Connection,
    user_id: UUID,
    action_code: str,
    points_delta: int,
    related_entity_type: Optional[str],
    related_entity_id: Optional[UUID],
) -> None:
    await conn.execute(
        """
        insert into rewards_ledger (user_id, action_code, points_delta, related_entity_type, related_entity_id)
        values ($1, $2, $3, $4, $5)
        """,
        user_id,
        action_code,
        points_delta,
        related_entity_type,
        related_entity_id,
    )


async def apply_points_delta(conn: asyncpg.Connection, user_id: UUID, delta: int) -> asyncpg.Record:
    # points_balance is spendable and floors at 0; lifetime_points only ever
    # accumulates the positive side (§10.1: it "never decreases").
    return await conn.fetchrow(
        """
        update profiles
        set points_balance = greatest(0, points_balance + $2),
            lifetime_points = lifetime_points + greatest($2, 0),
            updated_at = now()
        where id = $1
        returning points_balance, lifetime_points, citizen_tier, trust_score
        """,
        user_id,
        delta,
    )


async def tier_for_lifetime_points(conn: asyncpg.Connection, lifetime_points: int) -> str:
    row = await conn.fetchrow(
        """
        select tier from citizen_tier_thresholds
        where min_lifetime_points <= $1
        order by min_lifetime_points desc
        limit 1
        """,
        lifetime_points,
    )
    return row["tier"] if row else "bronze"


async def set_citizen_tier(conn: asyncpg.Connection, user_id: UUID, tier: str) -> None:
    await conn.execute("update profiles set citizen_tier = $2, updated_at = now() where id = $1", user_id, tier)


async def get_balance(conn: asyncpg.Connection, user_id: UUID) -> Optional[asyncpg.Record]:
    return await conn.fetchrow(
        "select points_balance, lifetime_points, citizen_tier, trust_score from profiles where id = $1", user_id
    )


async def list_ledger(conn: asyncpg.Connection, user_id: UUID, limit: int, offset: int) -> list[asyncpg.Record]:
    return await conn.fetch(
        """
        select * from rewards_ledger where user_id = $1
        order by created_at desc limit $2 offset $3
        """,
        user_id,
        limit,
        offset,
    )


# ── Trust score (§10.1/§10.3) ────────────────────────────────────────
TRUST_DELTAS: dict[str, float] = {
    "report_verified": 0.10,
    "report_resolved": 0.05,
    "report_auto_rejected": -0.05,
    "report_rejected_by_reviewer": -0.15,
    "report_fraudulent": -0.30,
}


async def insert_trust_event(
    conn: asyncpg.Connection, user_id: UUID, delta: float, reason_code: str, related_issue_id: Optional[UUID]
) -> None:
    await conn.execute(
        """
        insert into trust_score_events (user_id, delta, reason_code, related_issue_id)
        values ($1, $2, $3, $4)
        """,
        user_id,
        delta,
        reason_code,
        related_issue_id,
    )


async def apply_trust_delta(conn: asyncpg.Connection, user_id: UUID, delta: float) -> None:
    await conn.execute(
        """
        update profiles
        set trust_score = least(5.00, greatest(0.00, trust_score + $2)),
            updated_at = now()
        where id = $1
        """,
        user_id,
        delta,
    )
