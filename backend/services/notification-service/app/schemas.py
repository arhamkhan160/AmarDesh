from datetime import datetime
from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import BaseModel


class NotificationCreate(BaseModel):
    user_id: UUID
    template_code: str
    channel: str = "push"
    payload: dict[str, Any] = {}


class NotificationOut(BaseModel):
    id: UUID
    template_code: str
    channel: str
    payload: Optional[dict[str, Any]]
    status: str
    sent_at: Optional[datetime]
    read_at: Optional[datetime]
    created_at: datetime


class PreferenceUpdate(BaseModel):
    channel: Literal["push", "sms", "email"]
    category: str
    enabled: bool


class PreferenceOut(BaseModel):
    channel: str
    category: str
    enabled: bool
