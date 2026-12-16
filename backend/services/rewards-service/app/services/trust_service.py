"""§10.1/§10.3 — trust score events, bounded [0.00, 5.00]. Called only via
`POST /internal/trust-event` (§12.4)."""

from typing import Optional
from uuid import UUID

import asyncpg

from app.repositories.rewards_repo import TRUST_DELTAS, apply_trust_delta, insert_trust_event


async def record(conn: asyncpg.Connection, user_id: UUID, reason_code: str, related_issue_id: Optional[UUID]) -> None:
    delta = TRUST_DELTAS.get(reason_code)
    if delta is None:
        return  # unknown reason_code: no-op

    async with conn.transaction():
        await insert_trust_event(conn, user_id, delta, reason_code, related_issue_id)
        await apply_trust_delta(conn, user_id, delta)
