"""§11's trigger matrix, materialized: given (user_id, template_code,
channel, payload) from any other service's internal call, resolve
language + opt-out + render + deliver, and record the result."""

from typing import Any
from uuid import UUID

import asyncpg

from app.repositories import notifications_repo, preferences_repo, profiles_repo, templates_repo
from app.services.delivery_service import send
from app.services.template_service import render

# notification_preferences.category examples per §4.5 ('issue_updates',
# 'rewards', 'marketing') — mapped from each §11 template_code.
TEMPLATE_CATEGORY: dict[str, str] = {
    "issue_pending_review": "issue_updates",
    "issue_verified": "issue_updates",
    "issue_assigned": "issue_updates",
    "issue_resolved": "issue_updates",
    "issue_rejected": "issue_updates",
    "issue_duplicate": "issue_updates",
    "issue_escalated": "issue_updates",
    "issue_reopened": "issue_updates",
    "business_kyc_result": "business_updates",
    "sponsorship_confirmed": "business_updates",
    "sponsorship_released": "business_updates",
    "bid_won": "business_updates",
    "bid_lost": "business_updates",
    "commission_due": "business_updates",
    "redemption_confirmed": "rewards",
    "redemption_expired": "rewards",
    "tier_upgraded": "rewards",
    "leaderboard_rank": "rewards",
    "merit_awarded": "business_updates",
}
DEFAULT_CATEGORY = "general"


async def dispatch(
    conn: asyncpg.Connection, user_id: UUID, template_code: str, channel: str, payload: dict[str, Any]
) -> asyncpg.Record:
    category = TEMPLATE_CATEGORY.get(template_code, DEFAULT_CATEGORY)

    if not await preferences_repo.is_enabled(conn, user_id, channel, category):
        return await notifications_repo.create(conn, user_id, template_code, channel, payload, "queued")

    language = await profiles_repo.get_profile_language(conn, user_id)
    template = await templates_repo.get_template(conn, template_code, channel, language)
    if template is None:
        return await notifications_repo.create(conn, user_id, template_code, channel, payload, "failed")

    body = render(template["body_template"], payload)
    subject = render(template["subject"], payload) if template["subject"] else None

    delivered = await send(channel, user_id, subject, body)
    status = "sent" if delivered else "failed"
    return await notifications_repo.create(conn, user_id, template_code, channel, payload, status)
