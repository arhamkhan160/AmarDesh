"""§8 — Issue Lifecycle State Machine: an explicit transition table so an
invalid transition (e.g. `submitted -> resolved`) is a 409, not a silently
allowed write."""

from datetime import timedelta
from typing import Optional

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "submitted": {"ai_processing"},
    "ai_processing": {"rejected", "duplicate", "pending_review", "verified"},
    "pending_review": {"verified", "rejected"},
    "verified": {"assigned"},
    "assigned": {"in_progress"},
    "in_progress": {"resolved"},
    "resolved": {"reopened"},
    "reopened": {"in_progress"},
    "rejected": set(),
    "duplicate": set(),
}


def is_valid_transition(from_status: str, to_status: str) -> bool:
    return to_status in ALLOWED_TRANSITIONS.get(from_status, set())


# [tunable] severity_score (0.0-1.0) -> SLA window, per §8's illustrative numbers.
def sla_window_for_severity(severity_score: Optional[float]) -> timedelta:
    if severity_score is None:
        return timedelta(days=7)
    if severity_score >= 0.85:
        return timedelta(hours=24)
    if severity_score >= 0.65:
        return timedelta(hours=72)
    if severity_score >= 0.35:
        return timedelta(days=7)
    return timedelta(days=14)
