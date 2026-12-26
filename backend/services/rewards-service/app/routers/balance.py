from fastapi import APIRouter, Depends, HTTPException, Query

from app.dependencies import get_conn
from app.repositories import rewards_repo
from app.schemas import BalanceOut, LedgerEntryOut
from shared.auth import CurrentUser, get_current_user

router = APIRouter(tags=["rewards"])


@router.get("/rewards/balance", response_model=BalanceOut)
async def get_balance(conn=Depends(get_conn), user: CurrentUser = Depends(get_current_user)):
    row = await rewards_repo.get_balance(conn, user.id)
    if row is None:
        raise HTTPException(status_code=404, detail="Profile not found")
    return dict(row)


@router.get("/rewards/ledger", response_model=list[LedgerEntryOut])
async def get_ledger(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    conn=Depends(get_conn),
    user: CurrentUser = Depends(get_current_user),
):
    rows = await rewards_repo.list_ledger(conn, user.id, limit, offset)
    return [dict(r) for r in rows]
