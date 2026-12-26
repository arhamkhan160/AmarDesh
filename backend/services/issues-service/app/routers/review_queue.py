from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from app.dependencies import get_conn
from app.repositories import issues_repo, review_queue_repo
from app.schemas import ReviewDecisionRequest, ReviewQueueOut, ReviewReason, ReviewStatus
from app.services import issue_service
from shared.auth import CurrentUser, require_roles

router = APIRouter(tags=["review-queue"])


@router.get("/review-queue", response_model=list[ReviewQueueOut])
async def list_review_queue(
    status: Optional[ReviewStatus] = Query(None),
    reason: Optional[ReviewReason] = Query(None),
    conn=Depends(get_conn),
    user: CurrentUser = Depends(require_roles("authority", "admin")),
):
    jurisdiction_id = None if user.role == "admin" else user.jurisdiction_id
    rows = await review_queue_repo.list_queue(conn, status=status and status.value, reason=reason and reason.value, jurisdiction_id=jurisdiction_id)
    return [dict(r) for r in rows]


@router.patch("/review-queue/{review_id}")
async def resolve_review_item(
    review_id: UUID,
    body: ReviewDecisionRequest,
    conn=Depends(get_conn),
    user: CurrentUser = Depends(require_roles("authority", "admin")),
):
    review_row = await review_queue_repo.get(conn, review_id)
    if review_row is None:
        raise HTTPException(status_code=404, detail="Review item not found")

    if user.role == "authority":
        issue = await issues_repo.get_issue(conn, review_row["issue_id"])
        if issue is None or issue["jurisdiction_id"] != user.jurisdiction_id:
            raise HTTPException(status_code=403, detail="Not in your jurisdiction")

    updated_issue = await issue_service.resolve_review(conn, review_row, body.decision.value, body.category_id, user, body.note)
    return dict(updated_issue)
