"""§6 — Jurisdiction Assignment Workflow."""

from typing import Optional

import asyncpg

from app.repositories import jurisdictions_repo


async def assign_jurisdiction(conn: asyncpg.Connection, lat: float, lng: float):
    jurisdiction_id = await jurisdictions_repo.find_by_point_in_polygon(conn, lat, lng)
    if jurisdiction_id:
        return jurisdiction_id
    return await jurisdictions_repo.find_nearest_fallback(conn, lat, lng)
