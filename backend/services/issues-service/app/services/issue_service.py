"""Orchestrates the full issue lifecycle: §5 form validation, §6 jurisdiction
routing, §7 AI content-validity gate, §8 state transitions and their reward/
trust/notification side effects. Routers stay thin; all of this business
logic lives here per the repository/service/controller split (§1)."""

import logging
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

import asyncpg
import httpx
from fastapi import HTTPException

from app.repositories import categories_repo, issues_repo, review_queue_repo
from app.services import ai_gate_client, business_client, jurisdiction_service, notification_client, rewards_client
from app.services.form_validation import FormValidationError, validate_structured_data
from app.services.gate import evaluate_gate
from app.services.issue_lifecycle import ALLOWED_TRANSITIONS, is_valid_transition, sla_window_for_severity
from shared.auth import CurrentUser

logger = logging.getLogger(__name__)

# From-statuses a citizen/authority/admin may move an issue out of via the
# generic PATCH /issues/{id}/status endpoint. `submitted`/`ai_processing`/
# `pending_review` are system- and review-queue-driven only (§7, §12.1's
# separate /review-queue/{id} endpoint) and are deliberately excluded here.
MANUALLY_TRANSITIONABLE_FROM = {"verified", "assigned", "in_progress", "resolved", "reopened"}


async def submit_issue(conn: asyncpg.Connection, reporter: CurrentUser, payload) -> asyncpg.Record:
    category = await categories_repo.get(conn, payload.category_id)
    if category is None or not category["is_active"]:
        raise HTTPException(status_code=404, detail="Unknown or inactive category")

    try:
        validate_structured_data(category["form_schema"], payload.structured_data)
    except FormValidationError as exc:
        raise HTTPException(status_code=422, detail={"errors": exc.errors}) from exc

    is_anonymous = payload.is_anonymous and reporter.citizen_tier in ("silver", "gold", "platinum")

    issue = await issues_repo.create_issue(
        conn,
        reporter_id=reporter.id,
        category_id=payload.category_id,
        structured_data=payload.structured_data,
        description=payload.description,
        latitude=payload.latitude,
        longitude=payload.longitude,
        is_anonymous=is_anonymous,
    )
    media = await issues_repo.add_media(conn, issue["id"], payload.media_url, None)

    jurisdiction_id = await jurisdiction_service.assign_jurisdiction(conn, payload.latitude, payload.longitude)
    await issues_repo.set_jurisdiction(conn, issue["id"], jurisdiction_id)

    await issues_repo.change_status(conn, issue["id"], "submitted", "ai_processing", None)

    try:
        ai_result = await ai_gate_client.analyze(
            payload.media_url, payload.latitude, payload.longitude, payload.category_id
        )
    except httpx.HTTPError:
        # The report is already saved. With no AI verdict (engine asleep, photo unreadable) confidence
        # is 0, which sends it to a person; failing here would strand it and invite a second report.
        logger.warning("ai gate unavailable for issue=%s, sending to review", issue["id"], exc_info=True)
        ai_result = {}

    fraud_score = float(ai_result.get("fraud_score", 0.0))
    is_duplicate = bool(ai_result.get("is_duplicate", False))
    ai_confidence = float(ai_result.get("ai_confidence", 0.0))
    severity_score = ai_result.get("severity_score")
    suggested_category_raw = ai_result.get("suggested_category_id")
    suggested_category_id = UUID(suggested_category_raw) if suggested_category_raw else None
    top_prediction_confidence = float(ai_result.get("top_prediction_confidence", ai_confidence))

    await issues_repo.set_ai_result(conn, issue["id"], severity_score, ai_confidence)
    await issues_repo.set_media_ai_fields(
        conn,
        media["id"],
        phash=ai_result.get("phash"),
        embedding=ai_result.get("embedding"),
        fraud_score=fraud_score,
        fraud_flags=ai_result.get("fraud_flags"),
    )

    duplicate_of_raw = ai_result.get("duplicate_of_issue_id")
    if is_duplicate and duplicate_of_raw:
        await issues_repo.set_duplicate_of(conn, issue["id"], UUID(duplicate_of_raw))

    outcome = evaluate_gate(
        fraud_score=fraud_score,
        is_duplicate=is_duplicate,
        ai_confidence=ai_confidence,
        claimed_category_id=payload.category_id,
        suggested_category_id=suggested_category_id,
        top_prediction_confidence=top_prediction_confidence,
        citizen_tier=reporter.citizen_tier,
        trust_score=reporter.trust_score,
    )

    final_status = outcome.status

    # A jurisdiction-less issue never reaches an authority queue unnoticed
    # (§6 step 4) — downgrade an otherwise-auto-verified issue to review.
    if final_status == "verified" and jurisdiction_id is None:
        await review_queue_repo.create(conn, issue["id"], "no_jurisdiction_match", ai_confidence, None)
        final_status = "pending_review"
    elif final_status == "pending_review":
        await review_queue_repo.create(conn, issue["id"], outcome.reason, ai_confidence, outcome.ai_suggested_category_id)

    await issues_repo.change_status(conn, issue["id"], "ai_processing", final_status, None)

    if final_status == "rejected":
        await _handle_auto_fraud_reject(conn, reporter.id)
        await notification_client.notify(reporter.id, "issue_rejected", payload={"reason": "content_validity"})
    elif final_status == "duplicate":
        await notification_client.notify(
            reporter.id, "issue_duplicate", payload={"duplicate_of_issue_id": duplicate_of_raw}
        )
    elif final_status == "pending_review":
        await notification_client.notify(reporter.id, "issue_pending_review")
    elif final_status == "verified":
        await _apply_verified_side_effects(conn, issue["id"], reporter.id, payload.category_id, severity_score)

    return await issues_repo.get_issue(conn, issue["id"])


async def _handle_auto_fraud_reject(conn: asyncpg.Connection, reporter_id: UUID) -> None:
    # §8 nuance: repeated auto-rejects escalate from a gentle penalty to the
    # full "confirmed fraud" trust hit. [tunable] repeat threshold = 3rd strike.
    row = await conn.fetchrow(
        "select count(*) as n from issues where reporter_id = $1 and status = 'rejected'", reporter_id
    )
    if row["n"] >= 3:  # this one included
        await rewards_client.record_trust_event(reporter_id, "report_fraudulent")
    else:
        await rewards_client.record_trust_event(reporter_id, "report_auto_rejected")


async def _apply_verified_side_effects(
    conn: asyncpg.Connection,
    issue_id: UUID,
    reporter_id: UUID,
    category_id: UUID,
    severity_score: Optional[float],
) -> None:
    """Shared by both the auto-clear path (submit_issue) and the
    reviewer-clear path (resolve_review) — §10.2's note that
    `report_submitted` fires once, whichever path actually clears the gate."""
    sla_due_at = datetime.now(timezone.utc) + sla_window_for_severity(severity_score)
    await issues_repo.set_sla_due_at(conn, issue_id, sla_due_at)

    await rewards_client.award_points(reporter_id, "report_submitted", issue_id)

    has_prior = await issues_repo.has_prior_report_in_category(conn, reporter_id, category_id, issue_id)
    if not has_prior:
        await rewards_client.award_points(reporter_id, "first_report_in_category", issue_id)

    await notification_client.notify(reporter_id, "issue_verified")

    category = await categories_repo.get(conn, category_id)
    if category and category["is_marketplace_eligible"]:
        await business_client.create_marketplace_lead(issue_id)


async def resolve_review(
    conn: asyncpg.Connection,
    review_row: asyncpg.Record,
    decision: str,
    category_id_override: Optional[UUID],
    reviewer: CurrentUser,
    note: Optional[str] = None,
) -> asyncpg.Record:
    if review_row["status"] != "pending":
        raise HTTPException(status_code=409, detail="This review item was already resolved")

    issue = await issues_repo.get_issue(conn, review_row["issue_id"])
    if issue is None:
        raise HTTPException(status_code=404, detail="Issue not found")

    if decision == "approve":
        await issues_repo.change_status(conn, issue["id"], "pending_review", "verified", reviewer.id, note)
        await review_queue_repo.resolve(conn, review_row["id"], "approved", reviewer.id)
        await _apply_verified_side_effects(conn, issue["id"], issue["reporter_id"], issue["category_id"], issue["severity_score"])

    elif decision == "reject":
        await issues_repo.change_status(conn, issue["id"], "pending_review", "rejected", reviewer.id, note)
        await review_queue_repo.resolve(conn, review_row["id"], "rejected", reviewer.id)
        await rewards_client.award_points(issue["reporter_id"], "report_rejected", issue["id"])
        await rewards_client.record_trust_event(issue["reporter_id"], "report_rejected_by_reviewer", issue["id"])
        await notification_client.notify(issue["reporter_id"], "issue_rejected", payload={"reason": note or "reviewer_rejected"})

    elif decision == "recategorize":
        if category_id_override is None:
            raise HTTPException(status_code=422, detail="category_id is required when recategorizing")
        category = await categories_repo.get(conn, category_id_override)
        if category is None or not category["is_active"]:
            raise HTTPException(status_code=404, detail="Unknown or inactive category")
        await issues_repo.set_category(conn, issue["id"], category_id_override)
        await issues_repo.change_status(conn, issue["id"], "pending_review", "verified", reviewer.id, note)
        await review_queue_repo.resolve(conn, review_row["id"], "recategorized", reviewer.id)
        await _apply_verified_side_effects(conn, issue["id"], issue["reporter_id"], category_id_override, issue["severity_score"])

    else:
        raise HTTPException(status_code=422, detail=f"Unknown decision: {decision}")

    return await issues_repo.get_issue(conn, issue["id"])


async def apply_status_transition(
    conn: asyncpg.Connection,
    issue: asyncpg.Record,
    new_status: str,
    actor: CurrentUser,
    note: Optional[str],
) -> asyncpg.Record:
    current_status = issue["status"]
    if current_status not in MANUALLY_TRANSITIONABLE_FROM or not is_valid_transition(current_status, new_status):
        raise HTTPException(
            status_code=409, detail=f"Invalid transition: {current_status} -> {new_status}"
        )

    resolved_before = new_status == "resolved" and await issues_repo.was_resolved_before(conn, issue["id"])
    await issues_repo.change_status(conn, issue["id"], current_status, new_status, actor.id, note)

    if new_status == "assigned":
        await issues_repo.assign_authority(conn, issue["id"], actor.id)
        await rewards_client.award_points(issue["reporter_id"], "report_verified", issue["id"])
        await rewards_client.record_trust_event(issue["reporter_id"], "report_verified", issue["id"])
        await notification_client.notify(issue["reporter_id"], "issue_assigned")

    elif new_status == "in_progress" and current_status == "reopened":
        dispute = await issues_repo.get_open_dispute(conn, issue["id"])
        if dispute:
            await issues_repo.resolve_dispute(conn, dispute["id"], "upheld", actor.id)

    elif new_status == "resolved":
        if not resolved_before:  # §10.2: once per issue, however often it is reopened
            await rewards_client.award_points(issue["reporter_id"], "report_resolved", issue["id"])
            await rewards_client.record_trust_event(issue["reporter_id"], "report_resolved", issue["id"])
        await notification_client.notify(issue["reporter_id"], "issue_resolved", channel="sms")
        for upvoter_id in await issues_repo.list_upvoter_ids(conn, issue["id"]):
            await notification_client.notify(upvoter_id, "issue_resolved")

    return await issues_repo.get_issue(conn, issue["id"])


async def cast_vote(conn: asyncpg.Connection, issue: asyncpg.Record, voter: CurrentUser, vote_type: str) -> None:
    if issue["reporter_id"] == voter.id:  # §10.2: "a vote on someone else's report"
        raise HTTPException(status_code=403, detail="You can't vote on your own report")
    inserted = await issues_repo.add_vote(conn, issue["id"], voter.id, vote_type)
    if not inserted:
        raise HTTPException(status_code=409, detail="You have already voted on this issue")

    await rewards_client.award_points(voter.id, "vote_cast", issue["id"])

    if vote_type == "up" and issue["reporter_id"]:
        upvote_count = await issues_repo.count_upvotes(conn, issue["id"])
        if upvote_count <= 20:  # §10.2 cap: +20 per issue total credited to the reporter
            await rewards_client.award_points(issue["reporter_id"], "report_upvoted", issue["id"])


async def add_follow_up(conn: asyncpg.Connection, issue: asyncpg.Record, reporter: CurrentUser, media_url, note):
    if issue["reporter_id"] != reporter.id:
        raise HTTPException(status_code=403, detail="Only the original reporter can add follow-up evidence")
    return await issues_repo.add_follow_up(conn, issue["id"], reporter.id, media_url, note)


async def add_dispute(conn: asyncpg.Connection, issue: asyncpg.Record, citizen: CurrentUser, reason: str):
    if issue["reporter_id"] != citizen.id:
        raise HTTPException(status_code=403, detail="Only the original reporter can dispute a resolution")
    if issue["status"] != "resolved":
        raise HTTPException(status_code=409, detail="Only a resolved issue can be disputed")

    async with conn.transaction():
        dispute = await issues_repo.create_dispute(conn, issue["id"], citizen.id, reason)
        await issues_repo.change_status(conn, issue["id"], "resolved", "reopened", citizen.id, note=reason)

    if issue["assigned_authority_id"]:
        await notification_client.notify(issue["assigned_authority_id"], "issue_reopened")

    return dispute
