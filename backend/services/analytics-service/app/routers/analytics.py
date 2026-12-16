from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query

from app.dependencies import get_conn
from app.repositories import views_repo
from app.schemas import AreaKpiOut, BusinessImpactOut, CityGrowthPointOut
from shared.auth import CurrentUser, get_current_user, require_roles

router = APIRouter(tags=["analytics"])


@router.get("/analytics/kpis", response_model=list[AreaKpiOut])
async def get_kpis(conn=Depends(get_conn), user: CurrentUser = Depends(require_roles("authority", "admin"))):
    jurisdiction_id = None if user.role == "admin" else user.jurisdiction_id
    rows = await views_repo.get_area_kpis(conn, jurisdiction_id)
    return [dict(r) for r in rows]


@router.get("/analytics/business-impact", response_model=list[BusinessImpactOut])
async def get_business_impact(jurisdiction_id: Optional[UUID] = Query(None), conn=Depends(get_conn)):
    rows = await views_repo.get_business_impact(conn, jurisdiction_id)
    return [dict(r) for r in rows]


@router.get("/analytics/city-growth", response_model=list[CityGrowthPointOut])
async def get_city_growth(
    jurisdiction_id: Optional[UUID] = Query(None),
    days: int = Query(30, ge=1, le=365),
    conn=Depends(get_conn),
    user: CurrentUser = Depends(get_current_user),
):
    if user.role == "admin":
        pass
    elif user.role == "business":
        row = await conn.fetchrow(
            "select 1 from businesses where owner_id = $1 and tier = 'enterprise' limit 1", user.id
        )
        if row is None:
            raise HTTPException(status_code=403, detail="Requires an Enterprise-tier business (§9.2 DaaS)")
    else:
        raise HTTPException(status_code=403, detail="Requires admin or Enterprise-tier business access")

    rows = await views_repo.get_city_growth(conn, jurisdiction_id, days)
    return [dict(r) for r in rows]
