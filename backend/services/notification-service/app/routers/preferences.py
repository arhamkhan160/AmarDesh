from fastapi import APIRouter, Depends

from app.dependencies import get_conn
from app.repositories import preferences_repo
from app.schemas import PreferenceOut, PreferenceUpdate
from shared.auth import CurrentUser, get_current_user

router = APIRouter(tags=["notification-preferences"])


@router.get("/notification-preferences", response_model=list[PreferenceOut])
async def list_preferences(conn=Depends(get_conn), user: CurrentUser = Depends(get_current_user)):
    rows = await preferences_repo.list_for_user(conn, user.id)
    return [dict(r) for r in rows]


@router.patch("/notification-preferences", response_model=PreferenceOut)
async def update_preference(
    body: PreferenceUpdate, conn=Depends(get_conn), user: CurrentUser = Depends(get_current_user)
):
    row = await preferences_repo.upsert(conn, user.id, body.channel, body.category, body.enabled)
    return dict(row)
