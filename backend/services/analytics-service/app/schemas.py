from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class AreaKpiOut(BaseModel):
    jurisdiction_id: UUID
    jurisdiction_name: str
    open_issues: int
    resolved_last_30d: int
    avg_resolution_hours: Optional[float]


class BusinessImpactOut(BaseModel):
    business_id: UUID
    name: str
    jurisdiction_id: Optional[UUID]
    total_sponsorship_released: float
    issues_sponsored: int
    marketplace_jobs_completed: int
    avg_rating: Optional[float]
    active_merit_count: int


class CityGrowthPointOut(BaseModel):
    day: str
    jurisdiction_id: UUID
    issues_created: int
    issues_resolved: int
    sponsorship_released: float
