"""§10.1/§10.2 — points ledger + citizen tier progression. Called only via
`POST /internal/award` (§12.4) — no other service writes points directly."""

from typing import Optional
from uuid import UUID

import asyncpg

from app.repositories import rewards_repo
from app.services.notification_client import notify


async def award(
    conn: asyncpg.Connection,
    user_id: UUID,
    action_code: str,
    related_entity_type: Optional[str],
    related_entity_id: Optional[UUID],
) -> None:
    rule = await rewards_repo.get_active_rule(conn, action_code)
    if rule is None:
        return  # unknown/inactive action_code: no-op, not a hard failure for an internal caller

    async with conn.transaction():
        await rewards_repo.insert_ledger_entry(
            conn, user_id, action_code, rule["points"], related_entity_type, related_entity_id
        )
        updated = await rewards_repo.apply_points_delta(conn, user_id, rule["points"])

    new_tier = await rewards_repo.tier_for_lifetime_points(conn, updated["lifetime_points"])
    if new_tier != updated["citizen_tier"]:
        await rewards_repo.set_citizen_tier(conn, user_id, new_tier)
        await notify(user_id, "tier_upgraded", payload={"tier": new_tier})
