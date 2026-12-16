"""Internal-only endpoints — not routed through the public gateway (§3)."""

from fastapi import APIRouter, Depends

from app.dependencies import get_conn
from app.schemas import MarketplaceLeadInternalCreate
from app.services import marketplace_service, merit_service, sponsorship_service
from shared.auth import require_internal

router = APIRouter(tags=["internal"], dependencies=[Depends(require_internal)])


@router.post("/internal/marketplace-leads", status_code=204)
async def create_marketplace_lead(body: MarketplaceLeadInternalCreate, conn=Depends(get_conn)):
    """Called by issues-service when an issue clears the gate in a
    marketplace-eligible category (§9.4 step 1)."""
    await marketplace_service.create_lead_for_issue(conn, body.issue_id)


@router.post("/internal/jobs/recompute-merits", status_code=200)
async def recompute_merits(conn=Depends(get_conn)):
    await merit_service.recompute_all(conn)
    return {"status": "ok"}


@router.post("/internal/jobs/close-expired-bidding", status_code=200)
async def close_expired_bidding(conn=Depends(get_conn)):
    count = await marketplace_service.close_expired_bidding(conn)
    return {"closed": count}


@router.post("/internal/jobs/check-sponsorship-timeouts", status_code=200)
async def check_sponsorship_timeouts(conn=Depends(get_conn)):
    count = await sponsorship_service.check_timeouts(conn)
    return {"disputed": count}
