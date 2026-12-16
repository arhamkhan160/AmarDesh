"""Delivery adapters — push/SMS/email. No real provider credentials in this
pass (FCM/APNs for push, Twilio-style for SMS, SMTP for email); each adapter
logs the outbound message and reports success so the rest of the pipeline
(status tracking, read state) is fully wired end-to-end. Swap in a real
provider call per channel here — nothing else in notify_service.py needs
to change."""

import logging
from typing import Optional
from uuid import UUID

logger = logging.getLogger(__name__)


async def send_push(user_id: UUID, body: str) -> bool:
    logger.info("[push] to=%s body=%s", user_id, body)
    return True


async def send_sms(user_id: UUID, body: str) -> bool:
    logger.info("[sms] to=%s body=%s", user_id, body)
    return True


async def send_email(user_id: UUID, subject: Optional[str], body: str) -> bool:
    logger.info("[email] to=%s subject=%s body=%s", user_id, subject, body)
    return True


async def send(channel: str, user_id: UUID, subject: Optional[str], body: str) -> bool:
    if channel == "push":
        return await send_push(user_id, body)
    if channel == "sms":
        return await send_sms(user_id, body)
    if channel == "email":
        return await send_email(user_id, subject, body)
    return False
