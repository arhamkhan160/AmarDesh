from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import get_conn
from app.repositories import businesses_repo, documents_repo
from app.schemas import BusinessCreate, BusinessOut, BusinessVerificationUpdate, DocumentCreate
from app.services import kyc_service
from shared.auth import CurrentUser, get_current_user, require_roles

router = APIRouter(tags=["businesses"])


@router.post("/businesses", response_model=BusinessOut, status_code=201)
async def create_business(
    body: BusinessCreate, conn=Depends(get_conn), user: CurrentUser = Depends(get_current_user)
):
    business = await businesses_repo.create(
        conn, user.id, body.name, body.category, body.description, body.logo_url, body.jurisdiction_id
    )
    return dict(business)


@router.get("/businesses/{business_id}")
async def get_business(business_id: UUID, conn=Depends(get_conn)):
    business = await businesses_repo.get(conn, business_id)
    if business is None:
        raise HTTPException(status_code=404, detail="Business not found")

    summary = await businesses_repo.get_review_summary(conn, business_id)
    merits = await businesses_repo.list_active_merits(conn, business_id)

    result = dict(business)
    result["avg_rating"] = float(summary["avg_rating"]) if summary["avg_rating"] is not None else None
    result["review_count"] = summary["review_count"]
    result["active_merits"] = [m["merit_type"] for m in merits]
    return result


@router.post("/businesses/{business_id}/documents", status_code=201)
async def upload_document(
    business_id: UUID,
    body: DocumentCreate,
    conn=Depends(get_conn),
    user: CurrentUser = Depends(get_current_user),
):
    business = await businesses_repo.get(conn, business_id)
    if business is None:
        raise HTTPException(status_code=404, detail="Business not found")
    if business["owner_id"] != user.id:
        raise HTTPException(status_code=403, detail="Only the business owner can upload documents")

    document = await documents_repo.create(conn, business_id, body.document_type, body.file_url)
    return dict(document)


@router.patch("/businesses/{business_id}/verification", response_model=BusinessOut)
async def update_verification(
    business_id: UUID,
    body: BusinessVerificationUpdate,
    conn=Depends(get_conn),
    _admin: CurrentUser = Depends(require_roles("admin")),
):
    updated = await kyc_service.set_verification(conn, business_id, body.verification_status)
    return dict(updated)
