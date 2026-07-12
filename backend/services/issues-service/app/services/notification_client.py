"""Fires events per the §11 trigger matrix via notification-service's
internal `POST /notifications` (§12.5). Best-effort — a missed push
shouldn't fail the underlying status transition."""

import logging
from typing import Optional
from uuid import UUID

from shared.config import get_settings
from shared.internal_client import internal_post

logger = logging.getLogger(__name__)


async def notify(user_id: UUID, template_code: str, channel: str = "push", payload: Optional[dict] = None) -> None:
    settings = get_settings()
    try:
        await internal_post(
            settings.notification_service_url,
            "/notifications",
            {
                "user_id": str(user_id),
                "template_code": template_code,
                "channel": channel,
                "payload": payload or {},
            },
        )
    except Exception:
        logger.warning("notify failed: user=%s template=%s", user_id, template_code, exc_info=True)
