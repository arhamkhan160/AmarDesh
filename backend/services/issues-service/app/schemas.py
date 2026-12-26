from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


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
    description: Optional[str] = Field(None, max_length=5000)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    media_url: str = Field(pattern=r"^https?://", max_length=2000)
    is_anonymous: bool = False

    @field_validator("structured_data")
    @classmethod
    def _short_text(cls, data: dict[str, Any]) -> dict[str, Any]:
        # title and area ride in here next to the category's own answers
        for key, value in data.items():
            if isinstance(value, str) and len(value) > (2000 if key.endswith("_url") else 255):
                raise ValueError(f"'{key}' is too long")
            # both are shown publicly as images
            if key in ("photo_url", "thumb_url") and value and not str(value).startswith(("https://", "http://")):
                raise ValueError(f"'{key}' must be a web address")
        return data


class StatusUpdate(BaseModel):
    status: IssueStatus
    note: Optional[str] = Field(None, max_length=1000)


class VoteCreate(BaseModel):
    vote_type: str = Field(pattern="^(up|down)$")


class FollowUpCreate(BaseModel):
    media_url: Optional[str] = None
    note: Optional[str] = None


class DisputeCreate(BaseModel):
    reason: str = Field(min_length=1, max_length=1000)


class ReviewDecisionRequest(BaseModel):
    decision: ReviewDecisionInput
    category_id: Optional[UUID] = None
    note: Optional[str] = Field(None, max_length=1000)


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
    report_count: int = 1  # this report plus the duplicates that joined it


class HistoryOut(BaseModel):
    to_status: IssueStatus
    note: Optional[str]
    created_at: datetime


class ReviewQueueOut(BaseModel):
    id: UUID
    issue_id: UUID
    reason: ReviewReason
    ai_confidence: Optional[float]
    ai_suggested_category_id: Optional[UUID]
    status: ReviewStatus
    created_at: datetime
