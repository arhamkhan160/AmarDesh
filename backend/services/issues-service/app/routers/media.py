"""§5.1 — POST /media/upload: proxies a raw photo upload to imgbb. The
client never talks to imgbb directly and never sees IMGBB_API_KEY."""

from fastapi import APIRouter, Depends, File, UploadFile

from app.schemas import MediaUploadOut
from shared.auth import CurrentUser
from shared.config import get_settings
from shared.media import upload_to_imgbb
from shared.rate_limit import rate_limit_for_user

router = APIRouter(tags=["media"])


@router.post("/media/upload", response_model=MediaUploadOut)
async def upload_media(
    file: UploadFile = File(...),
    _user: CurrentUser = Depends(
        rate_limit_for_user("media_upload", get_settings().media_upload_rate_per_hour, 3600)
    ),
):
    result = await upload_to_imgbb(file)
    return MediaUploadOut(media_url=result["media_url"], thumb_url=result["thumb_url"])
