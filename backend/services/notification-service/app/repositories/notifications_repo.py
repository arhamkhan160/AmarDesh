from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

import asyncpg


async def create(
    conn: asyncpg.Connection, user_id: UUID, template_code: str, channel: str, payload: dict[str, Any], status: str
) -> asyncpg.Record:
    # sent_at computed in Python, not via a `$5 = 'sent'` SQL comparison —
    # asyncpg can't deduce a consistent type for the same parameter used
    # once as the enum column value and once in a text comparison.
    sent_at = datetime.now(timezone.utc) if status == "sent" else None
    return await conn.fetchrow(
        """
        insert into notifications (user_id, template_code, channel, payload, status, sent_at)
        values ($1, $2, $3, $4, $5, $6)
        returning *
        """,
        user_id,
        template_code,
        channel,
        payload,
        status,
        sent_at,
    )


async def list_for_user(conn: asyncpg.Connection, user_id: UUID, limit: int, offset: int) -> list[asyncpg.Record]:
    return await conn.fetch(
        "select * from notifications where user_id = $1 order by created_at desc limit $2 offset $3",
        user_id,
        limit,
        offset,
    )


async def mark_read(conn: asyncpg.Connection, notification_id: UUID, user_id: UUID) -> Optional[asyncpg.Record]:
    return await conn.fetchrow(
        "update notifications set read_at = now() where id = $1 and user_id = $2 returning *",
        notification_id,
        user_id,
    )
