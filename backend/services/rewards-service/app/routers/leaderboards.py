from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.dependencies import get_conn
from app.repositories import leaderboard_repo
from app.schemas import LeaderboardEntryOut

router = APIRouter(tags=["leaderboards"])


@router.get("/leaderboards", response_model=list[LeaderboardEntryOut])
async def get_leaderboards(
    jurisdiction_id: Optional[UUID] = Query(None),
    period_type: Optional[str] = Query(None),
    subject_type: Optional[str] = Query(None),
    conn=Depends(get_conn),
):
    rows = await leaderboard_repo.list_snapshots(conn, jurisdiction_id, period_type, subject_type)
    return [dict(r) for r in rows]
