from fastapi import APIRouter, Depends

from app.dependencies import get_conn
from app.repositories import categories_repo
from app.schemas import CategoryOut

router = APIRouter(tags=["categories"])


@router.get("/categories", response_model=list[CategoryOut])
async def list_categories(conn=Depends(get_conn)):
    rows = await categories_repo.list_active(conn)
    return [dict(r) for r in rows]
