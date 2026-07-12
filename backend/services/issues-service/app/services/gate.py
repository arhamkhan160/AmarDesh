"""§7 — AI Content-Validity Gate Workflow. Thresholds are [tunable]."""

from dataclasses import dataclass
from typing import Optional
from uuid import UUID

FRAUD_REJECT_THRESHOLD = 0.75
LOW_CONFIDENCE_THRESHOLD = 0.60
MISMATCH_CONFIDENCE_THRESHOLD = 0.75

# §10.4: Gold (and Platinum, which inherits Gold's perks) citizens with
# trust_score >= 2.0 skip the low-confidence review queue — still subject
# to the fraud/duplicate checks above, never a full bypass.
GOLD_TRUST_BYPASS_THRESHOLD = 2.0
TIERS_ELIGIBLE_FOR_BYPASS = {"gold", "platinum"}


@dataclass
class GateOutcome:
    status: str  # 'rejected' | 'duplicate' | 'pending_review' | 'verified'
    reason: Optional[str] = None
    ai_suggested_category_id: Optional[UUID] = None


def citizen_bypasses_low_confidence_review(citizen_tier: str, trust_score: float) -> bool:
    return citizen_tier in TIERS_ELIGIBLE_FOR_BYPASS and trust_score >= GOLD_TRUST_BYPASS_THRESHOLD


def evaluate_gate(
    *,
    fraud_score: float,
    is_duplicate: bool,
    ai_confidence: float,
    claimed_category_id: UUID,
    suggested_category_id: Optional[UUID],
    top_prediction_confidence: float,
    citizen_tier: str,
    trust_score: float,
) -> GateOutcome:
    if fraud_score > FRAUD_REJECT_THRESHOLD:
        return GateOutcome(status="rejected")

    if is_duplicate:
        return GateOutcome(status="duplicate")

    bypass = citizen_bypasses_low_confidence_review(citizen_tier, trust_score)

    if ai_confidence < LOW_CONFIDENCE_THRESHOLD and not bypass:
        return GateOutcome(status="pending_review", reason="low_confidence")

    mismatched = suggested_category_id is not None and str(suggested_category_id) != str(claimed_category_id)
    if mismatched and top_prediction_confidence > MISMATCH_CONFIDENCE_THRESHOLD and not bypass:
        return GateOutcome(
            status="pending_review",
            reason="category_mismatch",
            ai_suggested_category_id=suggested_category_id,
        )

    return GateOutcome(status="verified")
