from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.dependencies import get_conn
from app.repositories import jurisdictions_repo
from app.schemas import JurisdictionOut

router = APIRouter(tags=["jurisdictions"])


@router.get("/jurisdictions", response_model=list[JurisdictionOut])
async def list_jurisdictions(parent_id: Optional[UUID] = Query(None), conn=Depends(get_conn)):
    rows = await jurisdictions_repo.list_jurisdictions(conn, parent_id)
    return [dict(r) for r in rows]
