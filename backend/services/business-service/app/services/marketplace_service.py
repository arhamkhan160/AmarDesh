"""§9.4 — Service Marketplace (Bidding + Commission)."""

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

import asyncpg
from fastapi import HTTPException

from app.repositories import businesses_repo, issues_read_repo, marketplace_repo
from app.services.notification_client import notify
from app.services.payment_gateway import charge


async def create_lead_for_issue(conn: asyncpg.Connection, issue_id: UUID) -> None:
    """Called from `POST /internal/marketplace-leads` (issues-service ->
    here, §9.4 step 1). Idempotent — a re-delivered call must not create a
    second lead for the same issue."""
    existing = await marketplace_repo.get_lead_by_issue(conn, issue_id)
    if existing is not None:
        return
    await marketplace_repo.create_lead(conn, issue_id)


async def submit_bid(
    conn: asyncpg.Connection,
    lead_id: UUID,
    business_id: UUID,
    proposed_amount: float,
    eta_days: int,
    message: Optional[str],
) -> asyncpg.Record:
    business = await businesses_repo.get(conn, business_id)
    if business is None or business["verification_status"] != "verified":
        raise HTTPException(status_code=403, detail="Only a verified business may bid")

    lead = await marketplace_repo.get_lead(conn, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")
    # the nightly job closes leads; don't take late bids until it has run
    if lead["status"] != "open" or lead["bidding_closes_at"] <= datetime.now(timezone.utc):
        raise HTTPException(status_code=409, detail="Bidding is not open on this lead")

    return await marketplace_repo.create_bid(conn, lead_id, business_id, proposed_amount, eta_days, message)


async def select_bid(
    conn: asyncpg.Connection, lead_id: UUID, bid_id: UUID, authority_jurisdiction_id: Optional[UUID]
) -> asyncpg.Record:
    lead = await marketplace_repo.get_lead(conn, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")

    issue = await issues_read_repo.get_issue(conn, lead["issue_id"])
    if issue is None or issue["jurisdiction_id"] != authority_jurisdiction_id:
        raise HTTPException(status_code=403, detail="Not in your jurisdiction")

    if lead["status"] not in ("open", "bidding_closed"):
        raise HTTPException(status_code=409, detail="This lead is not open for bid selection")

    bid = await marketplace_repo.get_bid(conn, bid_id)
    if bid is None or bid["lead_id"] != lead_id:
        raise HTTPException(status_code=404, detail="Bid not found on this lead")

    await marketplace_repo.accept_bid(conn, lead_id, bid_id)

    commission_amount = float(bid["proposed_amount"]) * float(lead["commission_rate"])
    await marketplace_repo.create_commission(conn, lead_id, bid["business_id"], commission_amount)

    winning_business = await businesses_repo.get(conn, bid["business_id"])
    if winning_business:
        await notify(winning_business["owner_id"], "bid_won", channel="sms")
        await notify(winning_business["owner_id"], "commission_due", channel="email")

    for other_bid in await marketplace_repo.list_bids_for_lead(conn, lead_id):
        if other_bid["id"] != bid_id:
            other_business = await businesses_repo.get(conn, other_bid["business_id"])
            if other_business:
                await notify(other_business["owner_id"], "bid_lost")

    return await marketplace_repo.get_lead(conn, lead_id)


async def complete_lead(conn: asyncpg.Connection, lead_id: UUID, business_id: UUID) -> asyncpg.Record:
    lead = await marketplace_repo.get_lead(conn, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")

    bid = await marketplace_repo.get_bid(conn, lead["assigned_bid_id"]) if lead["assigned_bid_id"] else None
    if bid is None or bid["business_id"] != business_id:
        raise HTTPException(status_code=403, detail="Only the assigned bidder can complete this lead")
    if lead["status"] not in ("assigned", "in_progress"):
        raise HTTPException(status_code=409, detail="Lead must be assigned/in_progress to complete")

    await marketplace_repo.set_lead_status(conn, lead_id, "completed")
    return await marketplace_repo.get_lead(conn, lead_id)


async def pay_commission(conn: asyncpg.Connection, commission_id: UUID, business_id: UUID) -> asyncpg.Record:
    commission = await marketplace_repo.get_commission(conn, commission_id)
    if commission is None or commission["business_id"] != business_id:
        raise HTTPException(status_code=404, detail="Commission not found")
    if commission["payment_status"] == "paid":
        raise HTTPException(status_code=409, detail="Commission already paid")

    payment_reference = await charge("bkash", float(commission["commission_amount"]))
    return await marketplace_repo.mark_commission_paid(conn, commission_id, payment_reference)


async def close_expired_bidding(conn: asyncpg.Connection) -> int:
    expired = await marketplace_repo.list_expired_open_leads(conn)
    for lead in expired:
        await marketplace_repo.close_bidding(conn, lead["id"])
    return len(expired)
