"""Read-only access to issue_media for duplicate detection (§7) — the same
table issues-service owns; this service only ever SELECTs from it, never
writes (issues-service persists whatever /analyze returns)."""

from typing import Optional
from uuid import UUID

import asyncpg

# [tunable] cosine distance under which two photos count as the same report.
DUPLICATE_DISTANCE_THRESHOLD = 0.08
DUPLICATE_LOOKBACK_DAYS = 90
# [tunable] how close two reports must be: a street corner, plus phone GPS error.
DUPLICATE_RADIUS_M = 150


async def find_nearest_by_embedding(
    conn: asyncpg.Connection, embedding: list[float], latitude: float, longitude: float
) -> Optional[tuple[UUID, float]]:
    """The most similar photo of a case still open at this spot, or None. Resolved cases don't
    count: the same hole a month after it was fixed is a new problem."""
    # Materialized: the ivfflat index is approximate, and filtering after it could miss the match.
    row = await conn.fetchrow(
        f"""
        with nearby as materialized (
            select im.issue_id, im.embedding
            from issue_media im
            join issues i on i.id = im.issue_id
            where im.embedding is not null
              and i.deleted_at is null
              and i.status not in ('rejected', 'duplicate', 'resolved')
              and i.created_at > now() - interval '{DUPLICATE_LOOKBACK_DAYS} days'
              and st_distance(
                    st_setsrid(st_point(i.longitude, i.latitude), 4326)::geography,
                    st_setsrid(st_point($3, $2), 4326)::geography
                  ) <= {DUPLICATE_RADIUS_M}
        )
        select issue_id, embedding <=> $1 as distance from nearby order by distance limit 1
        """,
        embedding,
        latitude,
        longitude,
    )
    if row is None or row["distance"] is None or row["distance"] > DUPLICATE_DISTANCE_THRESHOLD:
        return None
    return row["issue_id"], float(row["distance"])
