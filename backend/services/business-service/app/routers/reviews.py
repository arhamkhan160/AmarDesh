from uuid import UUID

from fastapi import APIRouter, Depends

from app.dependencies import get_conn
from app.schemas import ReviewCreate, ReviewOut
from app.services import review_service
from shared.auth import CurrentUser, require_roles

router = APIRouter(tags=["reviews"])


@router.post("/businesses/{business_id}/reviews", response_model=ReviewOut, status_code=201)
async def create_review(
    business_id: UUID,
    body: ReviewCreate,
    conn=Depends(get_conn),
    citizen: CurrentUser = Depends(require_roles("citizen")),
):
    review = await review_service.create_review(
        conn,
        business_id,
        citizen.id,
        body.rating,
        body.comment,
        body.related_sponsorship_id,
        body.related_lead_id,
    )
    return dict(review)
