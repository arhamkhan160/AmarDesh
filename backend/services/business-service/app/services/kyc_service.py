"""§9.1 — KYC & Verification."""

from uuid import UUID

import asyncpg
from fastapi import HTTPException

from app.repositories import businesses_repo
from app.services.notification_client import notify

VALID_STATUSES = {"pending", "verified", "rejected", "suspended"}


async def set_verification(conn: asyncpg.Connection, business_id: UUID, status: str) -> asyncpg.Record:
    if status not in VALID_STATUSES:
        raise HTTPException(status_code=422, detail=f"Unknown verification_status: {status}")

    business = await businesses_repo.get(conn, business_id)
    if business is None:
        raise HTTPException(status_code=404, detail="Business not found")

    updated = await businesses_repo.set_verification(conn, business_id, status)

    if status == "verified":
        await conn.execute(
            """
            insert into business_merits (business_id, merit_type, expires_at, metadata)
            values ($1, 'verified', null, '{}')
            on conflict (business_id, merit_type, expires_at) do nothing
            """,
            business_id,
        )

    await notify(updated["owner_id"], "business_kyc_result", channel="email", payload={"status": status})
    return updated
