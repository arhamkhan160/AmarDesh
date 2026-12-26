from typing import AsyncIterator
from uuid import UUID

import asyncpg
from fastapi import Depends, HTTPException

from shared.auth import CurrentUser, require_roles
from shared.db import acquire


async def get_conn() -> AsyncIterator[asyncpg.Connection]:
    async with acquire() as conn:
        yield conn


async def current_business_id(
    conn: asyncpg.Connection = Depends(get_conn), owner: CurrentUser = Depends(require_roles("business"))
) -> UUID:
    """The signed-in owner's business. businesses.id is not the owner's profile id.
    With several, a verified one first, then the oldest."""
    business_id = await conn.fetchval(
        """
        select id from businesses where owner_id = $1
        order by (verification_status = 'verified') desc, created_at limit 1
        """,
        owner.id,
    )
    if business_id is None:
        raise HTTPException(status_code=403, detail="Register your business first")
    return business_id
