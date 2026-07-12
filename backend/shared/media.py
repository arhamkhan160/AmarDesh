"""imgbb upload proxy — spec §5.1. The client sends raw bytes here; this is
the only place `IMGBB_API_KEY` is used, and it never leaves the backend."""

import base64

import httpx
from fastapi import HTTPException, UploadFile

from shared.config import get_settings

IMGBB_UPLOAD_URL = "https://api.imgbb.com/1/upload"


async def upload_to_imgbb(file: UploadFile) -> dict:
    settings = get_settings()
    contents = await file.read()

    max_bytes = settings.media_upload_max_mb * 1024 * 1024
    if len(contents) > max_bytes:
        raise HTTPException(status_code=413, detail=f"Image exceeds {settings.media_upload_max_mb}MB limit")
    if not contents:
        raise HTTPException(status_code=422, detail="Empty file")

    encoded = base64.b64encode(contents)

    async with httpx.AsyncClient(timeout=20.0) as client:
        try:
            response = await client.post(
                IMGBB_UPLOAD_URL,
                params={"key": settings.imgbb_api_key},
                data={"image": encoded},
            )
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail="Image host unreachable, please retry") from exc

    if response.status_code != 200:
        raise HTTPException(status_code=502, detail="Image upload failed, please retry")

    payload = response.json()
    if not payload.get("success"):
        raise HTTPException(status_code=502, detail="Image upload failed, please retry")

    data = payload["data"]
    return {
        "media_url": data["url"],
        "thumb_url": (data.get("thumb") or {}).get("url", data["url"]),
        "delete_url": data.get("delete_url"),
    }
