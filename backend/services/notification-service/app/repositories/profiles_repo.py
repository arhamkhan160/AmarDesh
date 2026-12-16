"""Read-only lookup against `profiles` — needed for §4.1's
`preferred_language` (defaults 'bn') when picking a template variant."""

from uuid import UUID

import asyncpg


async def get_profile_language(conn: asyncpg.Connection, user_id: UUID) -> str:
    row = await conn.fetchrow("select preferred_language from profiles where id = $1", user_id)
    return row["preferred_language"] if row else "bn"
