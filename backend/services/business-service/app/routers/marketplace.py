from typing import Literal, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.dependencies import current_business_id, get_conn
from app.repositories import marketplace_repo
from app.schemas import BidCreate, BidOut, CommissionOut, LeadOut, SelectBidRequest
from app.services import marketplace_service
from shared.auth import CurrentUser, require_roles

router = APIRouter(tags=["marketplace"])


@router.get("/marketplace/leads", response_model=list[LeadOut])
async def list_leads(
    status: Optional[Literal["open", "bidding_closed", "assigned", "in_progress", "completed", "cancelled"]] = Query(None),
    jurisdiction_id: Optional[UUID] = Query(None),
    conn=Depends(get_conn),
    user: CurrentUser = Depends(require_roles("business", "authority")),
):
    effective_jurisdiction = jurisdiction_id
    if user.role == "authority" and effective_jurisdiction is None:
        effective_jurisdiction = user.jurisdiction_id
    rows = await marketplace_repo.list_leads(conn, status, effective_jurisdiction)
    return [dict(r) for r in rows]


@router.post("/marketplace/leads/{lead_id}/bids", response_model=BidOut, status_code=201)
async def submit_bid(
    lead_id: UUID,
    body: BidCreate,
    conn=Depends(get_conn),
    business_id: UUID = Depends(current_business_id),
):
    bid = await marketplace_service.submit_bid(
        conn, lead_id, business_id, body.proposed_amount, body.eta_days, body.message
    )
    return dict(bid)


@router.patch("/marketplace/leads/{lead_id}/select-bid", response_model=LeadOut)
async def select_bid(
    lead_id: UUID,
    body: SelectBidRequest,
    conn=Depends(get_conn),
    authority: CurrentUser = Depends(require_roles("authority")),
):
    lead = await marketplace_service.select_bid(conn, lead_id, body.bid_id, authority.jurisdiction_id)
    return dict(lead)


@router.post("/marketplace/leads/{lead_id}/complete", response_model=LeadOut)
async def complete_lead(
    lead_id: UUID, conn=Depends(get_conn), business_id: UUID = Depends(current_business_id)
):
    lead = await marketplace_service.complete_lead(conn, lead_id, business_id)
    return dict(lead)


@router.post("/marketplace/commissions/{commission_id}/pay", response_model=CommissionOut)
async def pay_commission(
    commission_id: UUID, conn=Depends(get_conn), business_id: UUID = Depends(current_business_id)
):
    commission = await marketplace_service.pay_commission(conn, commission_id, business_id)
    return dict(commission)
