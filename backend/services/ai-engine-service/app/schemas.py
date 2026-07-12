from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel


class AnalyzeRequest(BaseModel):
    media_url: str
    latitude: float
    longitude: float
    claimed_category_id: UUID


class AnalyzeResponse(BaseModel):
    category: UUID  # top-predicted category (§12.2's existing field)
    suggested_category_id: UUID  # same value, named for the §7 mismatch check
    severity_score: float
    is_duplicate: bool
    duplicate_of_issue_id: Optional[UUID] = None
    fraud_score: float
    ai_confidence: float  # model's confidence in the *claimed* category
    top_prediction_confidence: float  # model's confidence in its own top pick

    # Persisted by issues-service onto issue_media (§4.2) so later duplicate
    # checks (this same endpoint, next issue) have something to compare against.
    phash: str
    embedding: list[float]
    fraud_flags: dict[str, Any] = {}
