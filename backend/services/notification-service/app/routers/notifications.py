from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from app.dependencies import get_conn
from app.repositories import notifications_repo
from app.schemas import NotificationCreate, NotificationOut
from app.services import notify_service
from shared.auth import CurrentUser, get_current_user, require_internal

router = APIRouter(tags=["notifications"])


@router.post("/notifications", status_code=204, dependencies=[Depends(require_internal)])
async def create_notification(body: NotificationCreate, conn=Depends(get_conn)):
    """§12.5: internal-only — called by any service on the §11 trigger matrix events."""
    await notify_service.dispatch(conn, body.user_id, body.template_code, body.channel, body.payload)


@router.get("/notifications", response_model=list[NotificationOut])
async def list_notifications(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    conn=Depends(get_conn),
    user: CurrentUser = Depends(get_current_user),
):
    rows = await notifications_repo.list_for_user(conn, user.id, limit, offset)
    return [dict(r) for r in rows]


@router.patch("/notifications/{notification_id}/read", response_model=NotificationOut)
async def mark_read(notification_id: UUID, conn=Depends(get_conn), user: CurrentUser = Depends(get_current_user)):
    row = await notifications_repo.mark_read(conn, notification_id, user.id)
    if row is None:
        raise HTTPException(status_code=404, detail="Notification not found")
    return dict(row)
