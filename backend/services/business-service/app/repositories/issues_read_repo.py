"""Read-only cross-service lookups against issues-service's tables (§3's
`jurisdictions` reference-data pattern extends naturally here) — needed for
jurisdiction/reporter checks on sponsorships & marketplace leads."""

from typing import Optional
from uuid import UUID

import asyncpg


async def get_issue(conn: asyncpg.Connection, issue_id: UUID) -> Optional[asyncpg.Record]:
    return await conn.fetchrow(
        "select id, reporter_id, jurisdiction_id, category_id, status from issues where id = $1", issue_id
    )
