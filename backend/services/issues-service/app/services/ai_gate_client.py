"""Calls ai-engine-service's `POST /analyze` (§12.2, internal-only)."""

from uuid import UUID

from shared.config import get_settings
from shared.internal_client import internal_post


async def analyze(media_url: str, latitude: float, longitude: float, claimed_category_id: UUID) -> dict:
    settings = get_settings()
    return await internal_post(
        settings.ai_engine_service_url,
        "/analyze",
        {
            "media_url": media_url,
            "latitude": latitude,
            "longitude": longitude,
            "claimed_category_id": str(claimed_category_id),
        },
        timeout=30.0,
    )
