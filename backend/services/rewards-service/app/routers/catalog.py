from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.dependencies import get_conn
from app.repositories import catalog_repo
from app.schemas import CatalogItemOut, RedemptionOut
from app.services import redemption_service
from shared.auth import CurrentUser, get_current_user

router = APIRouter(tags=["reward-catalog"])


@router.get("/reward-catalog", response_model=list[CatalogItemOut])
async def list_catalog(jurisdiction_scope_id: Optional[UUID] = Query(None), conn=Depends(get_conn)):
    rows = await catalog_repo.list_catalog(conn, jurisdiction_scope_id)
    return [dict(r) for r in rows]


@router.post("/reward-catalog/{catalog_item_id}/redeem", response_model=RedemptionOut)
async def redeem_catalog_item(
    catalog_item_id: UUID,
    conn=Depends(get_conn),
    user: CurrentUser = Depends(get_current_user),
):
    redemption = await redemption_service.redeem(conn, user.id, catalog_item_id)
    return dict(redemption)
