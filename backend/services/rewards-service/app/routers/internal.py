"""§12.4 internal endpoints — the cross-service choreography point. Other
services never write points/trust score directly; they call these."""

from fastapi import APIRouter, Depends

from app.dependencies import get_conn
from app.schemas import AwardRequest, TrustEventRequest
from app.services import points_service, trust_service
from shared.auth import require_internal

router = APIRouter(tags=["internal"], dependencies=[Depends(require_internal)])


@router.post("/internal/award", status_code=204)
async def award(body: AwardRequest, conn=Depends(get_conn)):
    await points_service.award(conn, body.user_id, body.action_code, body.related_entity_type, body.related_entity_id)


@router.post("/internal/trust-event", status_code=204)
async def trust_event(body: TrustEventRequest, conn=Depends(get_conn)):
    await trust_service.record(conn, body.user_id, body.reason_code, body.related_issue_id)


@router.post("/internal/jobs/recompute-leaderboards", status_code=204)
async def recompute_leaderboards(conn=Depends(get_conn)):
    """Manual trigger for the §10.6 nightly job — useful for local dev/demo
    without standing up a separate scheduler (§14: no message broker in this
    pass). The background loop in app.jobs.scheduler calls this same code path
    automatically once every 24h in a running deployment."""
    from app.services import leaderboard_service

    await leaderboard_service.recompute_all(conn)


@router.post("/internal/jobs/expire-redemptions", status_code=200)
async def expire_redemptions(conn=Depends(get_conn)):
    from app.services import redemption_service

    count = await redemption_service.expire_stale_redemptions(conn)
    return {"expired": count}
