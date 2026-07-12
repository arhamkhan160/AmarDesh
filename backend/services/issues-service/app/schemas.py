from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class IssueStatus(str, Enum):
    submitted = "submitted"
    ai_processing = "ai_processing"
    pending_review = "pending_review"
    verified = "verified"
    assigned = "assigned"
    in_progress = "in_progress"
    resolved = "resolved"
    reopened = "reopened"
    rejected = "rejected"
    duplicate = "duplicate"


class ReviewReason(str, Enum):
    low_confidence = "low_confidence"
    category_mismatch = "category_mismatch"
    flagged_by_user = "flagged_by_user"
    no_jurisdiction_match = "no_jurisdiction_match"


class ReviewStatus(str, Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    recategorized = "recategorized"


class ReviewDecisionInput(str, Enum):
    approve = "approve"
    reject = "reject"
    recategorize = "recategorize"


# ── Requests ─────────────────────────────────────────────────────────
class IssueCreate(BaseModel):
    category_id: UUID
    structured_data: dict[str, Any] = Field(default_factory=dict)
    description: Optional[str] = None
    latitude: float
    longitude: float
    media_url: str
    is_anonymous: bool = False


class StatusUpdate(BaseModel):
    status: IssueStatus
    note: Optional[str] = None


class VoteCreate(BaseModel):
    vote_type: str = Field(pattern="^(up|down)$")


class FollowUpCreate(BaseModel):
    media_url: Optional[str] = None
    note: Optional[str] = None


class DisputeCreate(BaseModel):
    reason: str


class ReviewDecisionRequest(BaseModel):
    decision: ReviewDecisionInput
    category_id: Optional[UUID] = None


class MediaUploadOut(BaseModel):
    media_url: str
    thumb_url: str


# ── Responses ────────────────────────────────────────────────────────
class CategoryOut(BaseModel):
    id: UUID
    name: str
    slug: str
    icon: Optional[str]
    form_schema: dict[str, Any]
    is_marketplace_eligible: bool
    display_order: int


class JurisdictionOut(BaseModel):
    id: UUID
    name: str
    type: str
    parent_id: Optional[UUID]


class IssueOut(BaseModel):
    id: UUID
    reporter_id: Optional[UUID]
    jurisdiction_id: Optional[UUID]
    category_id: UUID
    structured_data: dict[str, Any]
    description: Optional[str]
    severity_score: Optional[float]
    ai_confidence: Optional[float]
    status: IssueStatus
    latitude: float
    longitude: float
    address: Optional[str]
    assigned_authority_id: Optional[UUID]
    duplicate_of_issue_id: Optional[UUID]
    is_anonymous: bool
    sla_due_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime


class ReviewQueueOut(BaseModel):
    id: UUID
    issue_id: UUID
    reason: ReviewReason
    ai_confidence: Optional[float]
    ai_suggested_category_id: Optional[UUID]
    status: ReviewStatus
    created_at: datetime
