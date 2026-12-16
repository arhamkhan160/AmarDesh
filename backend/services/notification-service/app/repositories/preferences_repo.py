from uuid import UUID

import asyncpg


async def is_enabled(conn: asyncpg.Connection, user_id: UUID, channel: str, category: str) -> bool:
    row = await conn.fetchrow(
        "select enabled from notification_preferences where user_id = $1 and channel = $2 and category = $3",
        user_id,
        channel,
        category,
    )
    return row["enabled"] if row else True  # default opt-in, no row yet


async def list_for_user(conn: asyncpg.Connection, user_id: UUID) -> list[asyncpg.Record]:
    return await conn.fetch("select * from notification_preferences where user_id = $1", user_id)


async def upsert(conn: asyncpg.Connection, user_id: UUID, channel: str, category: str, enabled: bool) -> asyncpg.Record:
    return await conn.fetchrow(
        """
        insert into notification_preferences (user_id, channel, category, enabled)
        values ($1, $2, $3, $4)
        on conflict (user_id, channel, category) do update set enabled = excluded.enabled
        returning *
        """,
        user_id,
        channel,
        category,
        enabled,
    )
