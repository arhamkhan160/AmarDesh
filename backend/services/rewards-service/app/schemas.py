from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel


class AwardRequest(BaseModel):
    user_id: UUID
    action_code: str
    related_entity_type: Optional[str] = None
    related_entity_id: Optional[UUID] = None


class TrustEventRequest(BaseModel):
    user_id: UUID
    reason_code: str
    related_issue_id: Optional[UUID] = None


class BalanceOut(BaseModel):
    points_balance: int
    lifetime_points: int
    citizen_tier: str
    trust_score: float


class LedgerEntryOut(BaseModel):
    id: UUID
    action_code: str
    points_delta: int
    related_entity_type: Optional[str]
    related_entity_id: Optional[UUID]
    created_at: datetime


class CatalogItemOut(BaseModel):
    id: UUID
    business_id: Optional[UUID]
    title: str
    description: Optional[str]
    points_cost: int
    stock_remaining: Optional[int]
    jurisdiction_scope_id: Optional[UUID]
    valid_until: Optional[datetime]


class RedemptionOut(BaseModel):
    id: UUID
    catalog_item_id: UUID
    points_spent: int
    redemption_code: str
    status: str
    created_at: datetime


class LeaderboardEntryOut(BaseModel):
    jurisdiction_id: UUID
    period_type: str
    subject_type: str
    subject_id: UUID
    rank: int
    score: float
    score_breakdown: Optional[dict[str, Any]]
