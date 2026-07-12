"""Notifies business-service to auto-create a marketplace lead when an issue
clears the gate in a marketplace-eligible category (§9.4 step 1)."""

import logging
from uuid import UUID

from shared.config import get_settings
from shared.internal_client import internal_post

logger = logging.getLogger(__name__)


async def create_marketplace_lead(issue_id: UUID) -> None:
    settings = get_settings()
    try:
        await internal_post(
            settings.business_service_url, "/internal/marketplace-leads", {"issue_id": str(issue_id)}
        )
    except Exception:
        logger.warning("create_marketplace_lead failed for issue=%s", issue_id, exc_info=True)
