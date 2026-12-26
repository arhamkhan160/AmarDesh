from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


# ── businesses ───────────────────────────────────────────────────────
class BusinessCreate(BaseModel):
    name: str
    category: Optional[str] = None
    description: Optional[str] = None
    logo_url: Optional[str] = None
    jurisdiction_id: Optional[UUID] = None


class BusinessVerificationUpdate(BaseModel):
    verification_status: str
    note: Optional[str] = None


class DocumentCreate(BaseModel):
    document_type: str
    file_url: str


class BusinessOut(BaseModel):
    id: UUID
    owner_id: UUID
    name: str
    category: Optional[str]
    description: Optional[str]
    logo_url: Optional[str]
    verification_status: str
    tier: str
    jurisdiction_id: Optional[UUID]
    created_at: datetime


# ── sponsorships ─────────────────────────────────────────────────────
class SponsorshipCreate(BaseModel):
    issue_id: UUID
    amount: float = Field(gt=0, lt=1e8)  # numeric(10,2)


class SponsorshipVerify(BaseModel):
    proof_media_url: str


class SponsorshipRelease(BaseModel):
    disbursement_reference: str


class SponsorshipOut(BaseModel):
    id: UUID
    business_id: UUID
    issue_id: UUID
    amount: float
    status: str
    payment_gateway: Optional[str]
    payment_reference: Optional[str]
    proof_media_url: Optional[str]
    disbursement_reference: Optional[str]
    created_at: datetime
    updated_at: datetime


# ── marketplace ──────────────────────────────────────────────────────
class BidCreate(BaseModel):
    proposed_amount: float = Field(gt=0, lt=1e8)
    eta_days: int = Field(ge=0, le=3650)
    message: Optional[str] = None


class SelectBidRequest(BaseModel):
    bid_id: UUID


class LeadOut(BaseModel):
    id: UUID
    issue_id: UUID
    status: str
    commission_rate: float
    assigned_bid_id: Optional[UUID]
    bidding_closes_at: datetime
    created_at: datetime


class BidOut(BaseModel):
    id: UUID
    lead_id: UUID
    business_id: UUID
    proposed_amount: float
    eta_days: int
    message: Optional[str]
    status: str
    created_at: datetime


class CommissionOut(BaseModel):
    id: UUID
    lead_id: UUID
    business_id: UUID
    commission_amount: float
    payment_status: str
    payment_reference: Optional[str]


# ── ads ──────────────────────────────────────────────────────────────
class AdCampaignCreate(BaseModel):
    title: str
    creative_text: Optional[str] = None
    creative_media_url: Optional[str] = None
    target_jurisdiction_id: Optional[UUID] = None
    budget_per_day: float = Field(gt=0, lt=1e8)
    starts_at: Optional[datetime] = None
    ends_at: Optional[datetime] = None


class AdCampaignStatusUpdate(BaseModel):
    status: str


class AdImpressionCreate(BaseModel):
    clicked: bool = False


class AdCampaignOut(BaseModel):
    id: UUID
    business_id: UUID
    title: str
    creative_text: Optional[str]
    creative_media_url: Optional[str]
    target_jurisdiction_id: Optional[UUID]
    budget_per_day: float
    spent_total: float
    status: str
    starts_at: Optional[datetime]
    ends_at: Optional[datetime]


# ── reviews ──────────────────────────────────────────────────────────
class ReviewCreate(BaseModel):
    rating: int
    comment: Optional[str] = None
    related_sponsorship_id: Optional[UUID] = None
    related_lead_id: Optional[UUID] = None


class ReviewOut(BaseModel):
    id: UUID
    business_id: UUID
    citizen_id: UUID
    rating: int
    comment: Optional[str]
    created_at: datetime


# ── internal ─────────────────────────────────────────────────────────
class MarketplaceLeadInternalCreate(BaseModel):
    issue_id: UUID
