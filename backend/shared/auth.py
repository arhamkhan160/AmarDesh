"""Supabase JWT verification (§13): supports both asymmetric ES256/JWKS
(default for projects created after 2025-10-01) and legacy HS256, chosen
per-token from its own `alg` header. After signature/expiry verification,
role/jurisdiction/trust_score are read back from `profiles` — the DB row,
not the token, is the authority for those (they can change between token
issuance and this request, e.g. a KYC/tier update)."""

from dataclasses import dataclass
from typing import Optional
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, Request
from jwt import PyJWKClient

from shared.config import get_settings
from shared.db import get_pool

_jwks_client: Optional[PyJWKClient] = None


def _get_jwks_client() -> PyJWKClient:
    global _jwks_client
    if _jwks_client is None:
        url = get_settings().supabase_jwks_url
        if not url:
            raise HTTPException(status_code=500, detail="SUPABASE_JWKS_URL not configured for ES256 tokens")
        _jwks_client = PyJWKClient(url)
    return _jwks_client


@dataclass
class CurrentUser:
    id: UUID
    role: str
    jurisdiction_id: Optional[UUID]
    trust_score: float
    citizen_tier: str


def _decode_token(token: str) -> dict:
    settings = get_settings()
    try:
        header = jwt.get_unverified_header(token)
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid token header") from exc

    alg = header.get("alg")
    try:
        if alg == "HS256":
            payload = jwt.decode(
                token,
                settings.supabase_jwt_secret,
                algorithms=["HS256"],
                options={"verify_aud": False},
            )
        elif alg == "ES256":
            signing_key = _get_jwks_client().get_signing_key_from_jwt(token)
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["ES256"],
                options={"verify_aud": False},
            )
        else:
            raise HTTPException(status_code=401, detail=f"Unsupported token alg: {alg}")
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=401, detail="Token expired") from exc
    except jwt.PyJWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid token") from exc
    return payload


async def get_current_user(request: Request) -> CurrentUser:
    auth_header = request.headers.get("authorization", "")
    if not auth_header.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = auth_header.split(" ", 1)[1]
    payload = _decode_token(token)

    sub = payload.get("sub")
    if not sub:
        raise HTTPException(status_code=401, detail="Token missing sub claim")

    pool = get_pool()
    row = await pool.fetchrow(
        "select id, role, jurisdiction_id, trust_score, citizen_tier "
        "from profiles where id = $1 and deleted_at is null",
        UUID(sub),
    )
    if row is None:
        raise HTTPException(status_code=401, detail="No profile found for this account")

    return CurrentUser(
        id=row["id"],
        role=row["role"],
        jurisdiction_id=row["jurisdiction_id"],
        trust_score=float(row["trust_score"]),
        citizen_tier=row["citizen_tier"],
    )


async def get_current_user_optional(request: Request) -> Optional[CurrentUser]:
    """For the handful of `any` (including unauthenticated) endpoints, e.g.
    `POST /ad-campaigns/{id}/impressions` (§12.3) — an anonymous view still
    counts, it just can't be attributed to a profile."""
    auth_header = request.headers.get("authorization", "")
    if not auth_header.lower().startswith("bearer "):
        return None
    try:
        return await get_current_user(request)
    except HTTPException:
        return None


def require_roles(*roles: str):
    """Dependency factory: 403s unless the caller's DB-sourced role is in `roles`."""

    async def _dependency(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if roles and user.role not in roles:
            raise HTTPException(status_code=403, detail=f"This action requires one of roles: {roles}")
        return user

    return _dependency


async def require_internal(request: Request) -> None:
    """Guards `internal`-only endpoints (§12): service-to-service calls carry
    a shared secret header, never routed through the public gateway."""
    token = request.headers.get("x-internal-token", "")
    if token != get_settings().internal_service_token:
        raise HTTPException(status_code=403, detail="Internal endpoint — not reachable from the public gateway")
