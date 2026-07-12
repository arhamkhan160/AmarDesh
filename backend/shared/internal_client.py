"""Thin helper for internal (service-to-service) calls — attaches the shared
secret every `internal`-only endpoint checks (see shared.auth.require_internal)."""

import httpx

from shared.config import get_settings


async def internal_post(base_url: str, path: str, json: dict, timeout: float = 10.0) -> dict:
    settings = get_settings()
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(
            f"{base_url}{path}",
            json=json,
            headers={"x-internal-token": settings.internal_service_token},
        )
    response.raise_for_status()
    return response.json() if response.content else {}
