"""§9.3 — Sponsorship (Escrow) Workflow."""

from typing import Optional
from uuid import UUID

import asyncpg
from fastapi import HTTPException

from app.repositories import businesses_repo, issues_read_repo, sponsorships_repo
from app.services.notification_client import notify
from app.services.payment_gateway import charge


async def create(conn: asyncpg.Connection, business_id: UUID, issue_id: UUID, amount: float) -> asyncpg.Record:
    business = await businesses_repo.get(conn, business_id)
    if business is None or business["verification_status"] != "verified":
        raise HTTPException(status_code=403, detail="Only a verified business may sponsor a fix")

    issue = await issues_read_repo.get_issue(conn, issue_id)
    if issue is None:
        raise HTTPException(status_code=404, detail="Issue not found")

    return await sponsorships_repo.create(conn, business_id, issue_id, amount)


async def escrow(conn: asyncpg.Connection, sponsorship_id: UUID, business_id: UUID) -> asyncpg.Record:
    sponsorship = await sponsorships_repo.get(conn, sponsorship_id)
    if sponsorship is None or sponsorship["business_id"] != business_id:
        raise HTTPException(status_code=404, detail="Sponsorship not found")
    if sponsorship["status"] != "pledged":
        raise HTTPException(status_code=409, detail="Sponsorship must be pledged before it can be escrowed")

    payment_reference = await charge("bkash", float(sponsorship["amount"]))
    updated = await sponsorships_repo.set_escrowed(conn, sponsorship_id, "bkash", payment_reference)

    business = await businesses_repo.get(conn, business_id)
    await notify(business["owner_id"], "sponsorship_confirmed", channel="sms")
    return updated


async def verify_work(
    conn: asyncpg.Connection,
    sponsorship_id: UUID,
    authority_jurisdiction_id: Optional[UUID],
    proof_media_url: str,
    authority_id: UUID,
) -> asyncpg.Record:
    sponsorship = await sponsorships_repo.get(conn, sponsorship_id)
    if sponsorship is None:
        raise HTTPException(status_code=404, detail="Sponsorship not found")
    if sponsorship["status"] != "escrowed":
        raise HTTPException(status_code=409, detail="Sponsorship must be escrowed before it can be verified")

    issue = await issues_read_repo.get_issue(conn, sponsorship["issue_id"])
    if issue is None or issue["jurisdiction_id"] != authority_jurisdiction_id:
        raise HTTPException(status_code=403, detail="Not in your jurisdiction")

    return await sponsorships_repo.set_work_verified(conn, sponsorship_id, proof_media_url, authority_id)


async def release(conn: asyncpg.Connection, sponsorship_id: UUID, disbursement_reference: str) -> asyncpg.Record:
    sponsorship = await sponsorships_repo.get(conn, sponsorship_id)
    if sponsorship is None:
        raise HTTPException(status_code=404, detail="Sponsorship not found")
    if sponsorship["status"] not in ("work_verified", "disputed"):
        raise HTTPException(
            status_code=409, detail="Sponsorship must be work_verified (or a resolved dispute) before release"
        )

    updated = await sponsorships_repo.set_released(conn, sponsorship_id, disbursement_reference)

    business = await businesses_repo.get(conn, sponsorship["business_id"])
    issue = await issues_read_repo.get_issue(conn, sponsorship["issue_id"])
    if business:
        await notify(business["owner_id"], "sponsorship_released", channel="sms")
    if issue and issue["reporter_id"]:
        await notify(issue["reporter_id"], "sponsorship_released", channel="sms")
    return updated


async def dispute(conn: asyncpg.Connection, sponsorship_id: UUID, citizen_id: Optional[UUID]) -> asyncpg.Record:
    sponsorship = await sponsorships_repo.get(conn, sponsorship_id)
    if sponsorship is None:
        raise HTTPException(status_code=404, detail="Sponsorship not found")

    if citizen_id is not None:
        issue = await issues_read_repo.get_issue(conn, sponsorship["issue_id"])
        if issue is None or issue["reporter_id"] != citizen_id:
            raise HTTPException(status_code=403, detail="Only the original reporter can dispute this sponsorship")

    if sponsorship["status"] not in ("escrowed", "work_verified"):
        raise HTTPException(status_code=409, detail="Only an escrowed or work_verified sponsorship can be disputed")

    return await sponsorships_repo.set_disputed(conn, sponsorship_id)


async def refund(conn: asyncpg.Connection, sponsorship_id: UUID) -> asyncpg.Record:
    """Not its own row in §12.3's endpoint table, but the state diagram in
    §9.3 requires `disputed -> refunded` to be reachable somehow — a small,
    admin-only gap-fill in the same spirit as §6's `no_jurisdiction_match`."""
    sponsorship = await sponsorships_repo.get(conn, sponsorship_id)
    if sponsorship is None:
        raise HTTPException(status_code=404, detail="Sponsorship not found")
    if sponsorship["status"] != "disputed":
        raise HTTPException(status_code=409, detail="Only a disputed sponsorship can be refunded")
    return await sponsorships_repo.set_refunded(conn, sponsorship_id)


async def check_timeouts(conn: asyncpg.Connection) -> int:
    """§9.3: no verification within the timeout window -> disputed
    automatically (system-triggered)."""
    timed_out = await sponsorships_repo.list_timed_out(conn)
    for sponsorship in timed_out:
        await sponsorships_repo.set_disputed(conn, sponsorship["id"])
    return len(timed_out)
