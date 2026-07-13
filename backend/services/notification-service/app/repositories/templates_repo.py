from typing import Optional

import asyncpg


async def get_template(conn: asyncpg.Connection, code: str, channel: str, language: str) -> Optional[asyncpg.Record]:
    row = await conn.fetchrow(
        "select * from notification_templates where code = $1 and channel = $2 and language = $3",
        code,
        channel,
        language,
    )
    if row is not None:
        return row
    # Fall back to English if this citizen's preferred_language has no
    # template seeded for this event yet (§11 note: bn/en are the baseline).
    return await conn.fetchrow(
        "select * from notification_templates where code = $1 and channel = $2 and language = 'en'",
        code,
        channel,
    )
