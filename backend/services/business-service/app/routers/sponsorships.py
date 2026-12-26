from uuid import UUID

from fastapi import APIRouter, Depends

from app.dependencies import current_business_id, get_conn
from app.schemas import SponsorshipCreate, SponsorshipOut, SponsorshipRelease, SponsorshipVerify
from app.services import sponsorship_service
from shared.auth import CurrentUser, get_current_user, require_roles

router = APIRouter(tags=["sponsorships"])


@router.post("/sponsorships", response_model=SponsorshipOut, status_code=201)
async def create_sponsorship(
    body: SponsorshipCreate, conn=Depends(get_conn), business_id: UUID = Depends(current_business_id)
):
    sponsorship = await sponsorship_service.create(conn, business_id, body.issue_id, body.amount)
    return dict(sponsorship)


@router.post("/sponsorships/{sponsorship_id}/escrow", response_model=SponsorshipOut)
async def escrow_sponsorship(
    sponsorship_id: UUID, conn=Depends(get_conn), business_id: UUID = Depends(current_business_id)
):
    sponsorship = await sponsorship_service.escrow(conn, sponsorship_id, business_id)
    return dict(sponsorship)


@router.post("/sponsorships/{sponsorship_id}/verify", response_model=SponsorshipOut)
async def verify_sponsorship(
    sponsorship_id: UUID,
    body: SponsorshipVerify,
    conn=Depends(get_conn),
    authority: CurrentUser = Depends(require_roles("authority")),
):
    sponsorship = await sponsorship_service.verify_work(
        conn, sponsorship_id, authority.jurisdiction_id, body.proof_media_url, authority.id
    )
    return dict(sponsorship)


@router.post("/sponsorships/{sponsorship_id}/release", response_model=SponsorshipOut)
async def release_sponsorship(
    sponsorship_id: UUID,
    body: SponsorshipRelease,
    conn=Depends(get_conn),
    _admin: CurrentUser = Depends(require_roles("admin")),
):
    sponsorship = await sponsorship_service.release(conn, sponsorship_id, body.disbursement_reference)
    return dict(sponsorship)


@router.post("/sponsorships/{sponsorship_id}/dispute", response_model=SponsorshipOut)
async def dispute_sponsorship(
    sponsorship_id: UUID, conn=Depends(get_conn), citizen: CurrentUser = Depends(get_current_user)
):
    sponsorship = await sponsorship_service.dispute(conn, sponsorship_id, citizen.id)
    return dict(sponsorship)


@router.post("/sponsorships/{sponsorship_id}/refund", response_model=SponsorshipOut)
async def refund_sponsorship(
    sponsorship_id: UUID, conn=Depends(get_conn), _admin: CurrentUser = Depends(require_roles("admin"))
):
    sponsorship = await sponsorship_service.refund(conn, sponsorship_id)
    return dict(sponsorship)
