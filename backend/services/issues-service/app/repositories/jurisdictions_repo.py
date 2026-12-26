"""Jurisdiction lookups backing the §6 assignment workflow."""

from typing import Optional
from uuid import UUID

import asyncpg


async def find_by_point_in_polygon(conn: asyncpg.Connection, lat: float, lng: float) -> Optional[UUID]:
    row = await conn.fetchrow(
        """
        select id from jurisdictions
        where type = 'ward'
          and boundary is not null
          and st_contains(boundary, st_setsrid(st_point($1, $2), 4326))
        limit 1
        """,
        lng,
        lat,
    )
    return row["id"] if row else None


async def find_nearest_fallback(conn: asyncpg.Connection, lat: float, lng: float) -> Optional[UUID]:
    row = await conn.fetchrow(
        """
        select id from jurisdictions
        where boundary is null
          and fallback_radius_km is not null
          and st_distance(
                st_setsrid(st_point(centroid_lng, centroid_lat), 4326)::geography,
                st_setsrid(st_point($1, $2), 4326)::geography
              ) <= fallback_radius_km * 1000
        -- a ward in range beats the city corporation that contains it (enum order: ward first)
        order by type, st_distance(
                st_setsrid(st_point(centroid_lng, centroid_lat), 4326)::geography,
                st_setsrid(st_point($1, $2), 4326)::geography
              ) asc
        limit 1
        """,
        lng,
        lat,
    )
    return row["id"] if row else None


async def get(conn: asyncpg.Connection, jurisdiction_id: UUID) -> Optional[asyncpg.Record]:
    return await conn.fetchrow("select * from jurisdictions where id = $1", jurisdiction_id)


async def get_parent_id(conn: asyncpg.Connection, jurisdiction_id: UUID) -> Optional[UUID]:
    row = await conn.fetchrow("select parent_id from jurisdictions where id = $1", jurisdiction_id)
    return row["parent_id"] if row else None


async def list_jurisdictions(conn: asyncpg.Connection, parent_id: Optional[UUID]) -> list[asyncpg.Record]:
    if parent_id is None:
        return await conn.fetch("select * from jurisdictions where parent_id is null order by name")
    return await conn.fetch("select * from jurisdictions where parent_id = $1 order by name", parent_id)
