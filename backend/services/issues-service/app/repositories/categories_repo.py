from typing import Optional
from uuid import UUID

import asyncpg


async def list_active(conn: asyncpg.Connection) -> list[asyncpg.Record]:
    return await conn.fetch(
        "select * from issue_categories where is_active = true order by display_order"
    )


async def get(conn: asyncpg.Connection, category_id: UUID) -> Optional[asyncpg.Record]:
    return await conn.fetchrow("select * from issue_categories where id = $1", category_id)
