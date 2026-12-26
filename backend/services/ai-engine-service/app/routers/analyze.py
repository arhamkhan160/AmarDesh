"""§12.2 — POST /analyze, internal-only (§3: ai-engine-service is never
routed through the public gateway)."""

import io
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException
from PIL import Image

from app.dependencies import get_conn
from app.repositories import categories_repo, media_repo
from app.schemas import AnalyzeRequest, AnalyzeResponse
from app.services.classifier import classify
from app.services.duplicate import compute_embedding, compute_phash
from shared.auth import require_internal

router = APIRouter(tags=["analyze"])


@router.post("/analyze", response_model=AnalyzeResponse, dependencies=[Depends(require_internal)])
async def analyze(body: AnalyzeRequest, conn=Depends(get_conn)):
    categories = await categories_repo.list_active_slugs(conn)
    slug_by_id = dict(categories)
    id_by_slug = {slug: cid for cid, slug in categories}

    claimed_slug = slug_by_id.get(str(body.claimed_category_id))
    if claimed_slug is None:
        raise HTTPException(status_code=422, detail="Unknown claimed_category_id")

    async with httpx.AsyncClient(timeout=20.0) as client:
        try:
            image_response = await client.get(body.media_url)
            image_response.raise_for_status()
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail="Could not fetch media_url for analysis") from exc

    image_bytes = image_response.content

    try:
        result = classify(image_bytes, [slug for _, slug in categories], claimed_slug)
        embedding = compute_embedding(image_bytes)
        phash = compute_phash(image_bytes)
    except (OSError, Image.DecompressionBombError) as exc:  # PIL: not an image, or cut short
        raise HTTPException(status_code=422, detail="media_url is not a readable image") from exc

    duplicate_match = await media_repo.find_nearest_by_embedding(conn, embedding, body.latitude, body.longitude)
    is_duplicate = duplicate_match is not None
    duplicate_of_issue_id = duplicate_match[0] if duplicate_match else None

    top_category_id = UUID(id_by_slug[result.top_slug])

    return AnalyzeResponse(
        category=top_category_id,
        suggested_category_id=top_category_id,
        severity_score=result.severity_score,
        is_duplicate=is_duplicate,
        duplicate_of_issue_id=duplicate_of_issue_id,
        fraud_score=result.fraud_score,
        ai_confidence=result.claimed_confidence,
        top_prediction_confidence=result.top_confidence,
        phash=phash,
        embedding=embedding,
        fraud_flags={"has_exif": _has_exif(image_bytes)},
    )


def _has_exif(image_bytes: bytes) -> bool:
    try:
        image = Image.open(io.BytesIO(image_bytes))
        return bool(getattr(image, "_getexif", lambda: None)())
    except Exception:
        return False
