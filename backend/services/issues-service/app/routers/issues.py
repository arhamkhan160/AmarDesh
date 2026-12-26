from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from app.dependencies import get_conn
from app.repositories import issues_repo
from app.schemas import (
    DisputeCreate,
    FollowUpCreate,
    HistoryOut,
    IssueCreate,
    IssueOut,
    IssueStatus,
    StatusUpdate,
    VoteCreate,
)
from app.services import issue_service
from shared.auth import CurrentUser, get_current_user, require_roles
from shared.rate_limit import rate_limit_for_user

router = APIRouter(tags=["issues"])

REPORTS_PER_DAY = 20  # [tunable] §13
VOTES_PER_DAY = 10  # [tunable] §13, matches §10.2's vote_cast cap


def _redact_if_anonymous(issue: dict, viewer: CurrentUser) -> dict:
    if issue.get("is_anonymous") and viewer.role != "admin" and issue.get("reporter_id") != viewer.id:
        issue = dict(issue)
        issue["reporter_id"] = None
    return issue


# Until a ward office has checked a report, only its reporter and staff can see it.
UNCHECKED = {"submitted", "ai_processing", "pending_review"}


async def _visible_issue(conn, issue_id: UUID, viewer: CurrentUser):
    issue = await issues_repo.get_issue(conn, issue_id)
    staff = viewer.role in ("authority", "admin")
    if issue is None or (issue["status"] in UNCHECKED and not staff and issue["reporter_id"] != viewer.id):
        raise HTTPException(status_code=404, detail="Issue not found")
    return issue


@router.get("/me")
async def me(user: CurrentUser = Depends(get_current_user)):
    """The signed-in user's profile as the services see it (the frontend's role switch)."""
    return {
        "id": user.id,
        "role": user.role,
        "jurisdiction_id": user.jurisdiction_id,
        "citizen_tier": user.citizen_tier,
    }


@router.post("/issues", response_model=IssueOut, status_code=201)
async def create_issue(
    payload: IssueCreate,
    conn=Depends(get_conn),
    reporter: CurrentUser = Depends(rate_limit_for_user("issue_submit", REPORTS_PER_DAY, 86400)),
):
    if reporter.role != "citizen":
        raise HTTPException(status_code=403, detail="Only citizens submit issues")
    issue = await issue_service.submit_issue(conn, reporter, payload)
    return dict(issue)


@router.get("/issues", response_model=list[IssueOut])
async def list_issues(
    jurisdiction_id: Optional[UUID] = Query(None),
    status: Optional[IssueStatus] = Query(None),
    category_id: Optional[UUID] = Query(None),
    assigned_authority_id: Optional[UUID] = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    conn=Depends(get_conn),
    user: CurrentUser = Depends(get_current_user),
):
    effective_jurisdiction = jurisdiction_id
    if user.role == "authority" and effective_jurisdiction is None:
        effective_jurisdiction = user.jurisdiction_id

    rows = await issues_repo.list_issues(
        conn,
        jurisdiction_id=effective_jurisdiction,
        status=status.value if status else None,
        category_id=category_id,
        assigned_authority_id=assigned_authority_id,
        viewer_id=user.id,
        viewer_role=user.role,
        limit=limit,
        offset=offset,
    )
    return [_redact_if_anonymous(dict(r), user) for r in rows]


@router.get("/issues/public")
async def public_issues(conn=Depends(get_conn)):
    """The public map: no sign-in. Only issues a ward office has verified, and nothing
    that identifies the reporter. Category form fields stay private; title, area and photo are shown."""
    rows = await conn.fetch(
        """
        select i.id, i.status, i.latitude, i.longitude, i.address, i.description, i.severity_score,
               i.created_at, i.updated_at, i.structured_data->>'title' as title,
               i.structured_data->>'area' as area, i.structured_data->>'photo_url' as photo_url,
               i.structured_data->>'thumb_url' as thumb_url,
               c.slug as category, j.name as ward,
               1 + (select count(*) from issues d where d.duplicate_of_issue_id = i.id) as report_count
        from issues i
        join issue_categories c on c.id = i.category_id
        left join jurisdictions j on j.id = i.jurisdiction_id
        where i.deleted_at is null
          and i.status in ('verified', 'assigned', 'in_progress', 'reopened', 'resolved')
        order by i.created_at desc
        limit 500
        """
    )  # ponytail: newest 500, add a bounding-box filter when the city has more open issues than that
    return [dict(r) for r in rows]


@router.get("/issues/{issue_id}", response_model=IssueOut)
async def get_issue(issue_id: UUID, conn=Depends(get_conn), user: CurrentUser = Depends(get_current_user)):
    return _redact_if_anonymous(dict(await _visible_issue(conn, issue_id, user)), user)


@router.get("/issues/{issue_id}/history", response_model=list[HistoryOut])
async def get_history(issue_id: UUID, conn=Depends(get_conn), user: CurrentUser = Depends(get_current_user)):
    """Every move of the case with the office's note. Who made the move is not included."""
    await _visible_issue(conn, issue_id, user)
    return [dict(r) for r in await issues_repo.list_history(conn, issue_id)]


@router.patch("/issues/{issue_id}/status", response_model=IssueOut)
async def update_status(
    issue_id: UUID,
    body: StatusUpdate,
    conn=Depends(get_conn),
    user: CurrentUser = Depends(require_roles("authority", "admin")),
):
    issue = await issues_repo.get_issue(conn, issue_id)
    if issue is None:
        raise HTTPException(status_code=404, detail="Issue not found")
    if user.role == "authority" and issue["jurisdiction_id"] != user.jurisdiction_id:
        raise HTTPException(status_code=403, detail="Not in your jurisdiction")

    updated = await issue_service.apply_status_transition(conn, issue, body.status.value, user, body.note)
    return dict(updated)


@router.post("/issues/{issue_id}/votes", status_code=204)
async def vote_on_issue(
    issue_id: UUID,
    body: VoteCreate,
    conn=Depends(get_conn),
    voter: CurrentUser = Depends(rate_limit_for_user("vote_cast", VOTES_PER_DAY, 86400)),
):
    issue = await _visible_issue(conn, issue_id, voter)
    await issue_service.cast_vote(conn, issue, voter, body.vote_type)


@router.post("/issues/{issue_id}/follow-ups", status_code=201)
async def add_follow_up(
    issue_id: UUID,
    body: FollowUpCreate,
    conn=Depends(get_conn),
    reporter: CurrentUser = Depends(get_current_user),
):
    issue = await issues_repo.get_issue(conn, issue_id)
    if issue is None:
        raise HTTPException(status_code=404, detail="Issue not found")
    follow_up = await issue_service.add_follow_up(conn, issue, reporter, body.media_url, body.note)
    return dict(follow_up)


@router.post("/issues/{issue_id}/disputes", status_code=201)
async def dispute_issue(
    issue_id: UUID,
    body: DisputeCreate,
    conn=Depends(get_conn),
    citizen: CurrentUser = Depends(get_current_user),
):
    issue = await issues_repo.get_issue(conn, issue_id)
    if issue is None:
        raise HTTPException(status_code=404, detail="Issue not found")
    dispute = await issue_service.add_dispute(conn, issue, citizen, body.reason)
    return dict(dispute)
