"""Read-only access to issue_media for duplicate detection (§7) — the same
table issues-service owns; this service only ever SELECTs from it, never
writes (issues-service persists whatever /analyze returns)."""

from typing import Optional
from uuid import UUID

import asyncpg

# [tunable] cosine distance under which two photos count as the same report.
DUPLICATE_DISTANCE_THRESHOLD = 0.08
DUPLICATE_LOOKBACK_DAYS = 90


async def find_nearest_by_embedding(
    conn: asyncpg.Connection, embedding: list[float]
) -> Optional[tuple[UUID, float]]:
    row = await conn.fetchrow(
        f"""
        select im.issue_id, im.embedding <=> $1 as distance
        from issue_media im
        join issues i on i.id = im.issue_id
        where im.embedding is not null
          and i.status not in ('rejected', 'duplicate')
          and i.created_at > now() - interval '{DUPLICATE_LOOKBACK_DAYS} days'
        order by im.embedding <=> $1
        limit 1
        """,
        embedding,
    )
    if row is None:
        return None
    return row["issue_id"], float(row["distance"])
