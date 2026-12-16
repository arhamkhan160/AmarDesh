"""Admin-only: list everyone and change their role (the admin People page)."""
from typing import Literal, Optional
from uuid import UUID

import asyncpg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.dependencies import get_conn
from shared.auth import CurrentUser, require_roles

router = APIRouter(tags=["users"])
admin_only = require_roles("admin")

_LIST = """select p.id, u.email, p.full_name, p.role::text as role, p.jurisdiction_id, p.created_at
from profiles p join auth.users u on u.id = p.id
where p.deleted_at is null
order by p.created_at desc"""


class RoleUpdate(BaseModel):
    role: Literal["citizen", "authority", "business", "admin"]
    jurisdiction_id: Optional[UUID] = None


@router.get("/users")
async def list_users(_admin: CurrentUser = Depends(admin_only), conn=Depends(get_conn)):
    return [dict(r) for r in await conn.fetch(_LIST)]


@router.patch("/users/{user_id}/role")
async def set_role(user_id: UUID, body: RoleUpdate, admin: CurrentUser = Depends(admin_only), conn=Depends(get_conn)):
    # An admin can't change their own role, so there's always at least one admin left.
    if str(user_id) == str(admin.id):
        raise HTTPException(status_code=400, detail="You can't change your own role.")
    if body.role == "authority" and not body.jurisdiction_id:
        raise HTTPException(status_code=400, detail="A ward office account needs a jurisdiction.")
    try:
        row = await conn.fetchrow(
            "update profiles set role = $2::user_role, jurisdiction_id = $3, updated_at = now() where id = $1 "
            "returning id, role::text as role, jurisdiction_id",
            user_id, body.role, body.jurisdiction_id if body.role == "authority" else None,
        )
    except asyncpg.ForeignKeyViolationError:
        raise HTTPException(status_code=400, detail="That jurisdiction doesn't exist.")
    if not row:
        raise HTTPException(status_code=404, detail="No such user.")
    return dict(row)
