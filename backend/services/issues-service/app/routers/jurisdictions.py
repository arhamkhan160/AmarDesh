from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.dependencies import get_conn
from app.repositories import jurisdictions_repo
from app.schemas import JurisdictionOut

router = APIRouter(tags=["jurisdictions"])


@router.get("/jurisdictions", response_model=list[JurisdictionOut])
async def list_jurisdictions(
    parent_id: Optional[UUID] = Query(None),
    all: bool = Query(False, description="Every jurisdiction, wards included"),
    conn=Depends(get_conn),
):
    if all:
        return [dict(r) for r in await conn.fetch("select * from jurisdictions order by name")]
    rows = await jurisdictions_repo.list_jurisdictions(conn, parent_id)
    return [dict(r) for r in rows]
