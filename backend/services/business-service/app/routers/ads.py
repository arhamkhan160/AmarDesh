from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.dependencies import get_conn
from app.schemas import AdCampaignCreate, AdCampaignStatusUpdate, AdImpressionCreate
from app.services import ad_service
from shared.auth import CurrentUser, get_current_user_optional, require_roles

router = APIRouter(tags=["ads"])


@router.post("/ad-campaigns", status_code=201)
async def create_campaign(
    body: AdCampaignCreate, conn=Depends(get_conn), business: CurrentUser = Depends(require_roles("business"))
):
    campaign = await ad_service.create_campaign(conn, business.id, body)
    return dict(campaign)


@router.patch("/ad-campaigns/{campaign_id}")
async def update_campaign(
    campaign_id: UUID,
    body: AdCampaignStatusUpdate,
    conn=Depends(get_conn),
    business: CurrentUser = Depends(require_roles("business")),
):
    campaign = await ad_service.update_campaign_status(conn, campaign_id, business.id, body.status)
    return dict(campaign)


@router.get("/ad-campaigns/active")
async def list_active_campaigns(jurisdiction_id: Optional[UUID] = Query(None), conn=Depends(get_conn)):
    return await ad_service.list_active_ranked(conn, jurisdiction_id)


@router.post("/ad-campaigns/{campaign_id}/impressions", status_code=204)
async def record_impression(
    campaign_id: UUID,
    body: AdImpressionCreate,
    conn=Depends(get_conn),
    user: Optional[CurrentUser] = Depends(get_current_user_optional),
):
    await ad_service.record_impression(conn, campaign_id, user.id if user else None, body.clicked)
