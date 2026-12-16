"""Calls rewards-service's internal award/trust endpoints (§12.4) — the
cross-service choreography point named in §8/§10: issues-service never
writes points or trust score directly, it calls these. Failures are logged,
not raised — a missed points credit shouldn't roll back a status transition
that already committed (no message broker/outbox in this pass, §14)."""

import logging
from typing import Optional
from uuid import UUID

from shared.config import get_settings
from shared.internal_client import internal_post

logger = logging.getLogger(__name__)


async def award_points(user_id: UUID, action_code: str, related_entity_id: Optional[UUID] = None) -> None:
    settings = get_settings()
    try:
        await internal_post(
            settings.rewards_service_url,
            "/internal/award",
            {
                "user_id": str(user_id),
                "action_code": action_code,
                "related_entity_type": "issue",
                "related_entity_id": str(related_entity_id) if related_entity_id else None,
            },
        )
    except Exception:
        logger.warning("award_points failed: user=%s action=%s", user_id, action_code, exc_info=True)


async def record_trust_event(user_id: UUID, reason_code: str, related_issue_id: Optional[UUID] = None) -> None:
    settings = get_settings()
    try:
        await internal_post(
            settings.rewards_service_url,
            "/internal/trust-event",
            {
                "user_id": str(user_id),
                "reason_code": reason_code,
                "related_issue_id": str(related_issue_id) if related_issue_id else None,
            },
        )
    except Exception:
        logger.warning("record_trust_event failed: user=%s reason=%s", user_id, reason_code, exc_info=True)
