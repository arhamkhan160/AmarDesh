"""Read-only access to issue_categories — ai-engine-service doesn't own this
table (issues-service does, §3) but needs the slug list to score against."""

import asyncpg


async def list_active_slugs(conn: asyncpg.Connection) -> list[tuple[str, str]]:
    rows = await conn.fetch(
        "select id, slug from issue_categories where is_active = true order by display_order"
    )
    return [(str(r["id"]), r["slug"]) for r in rows]
