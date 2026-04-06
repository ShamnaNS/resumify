import uuid
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException

from app.config import settings
from app.models.schemas import UploadResponse
from app.utils.validators import validate_upload
from app.services.parser_service import parse

router = APIRouter()


@router.post("/upload-resume", response_model=UploadResponse)
async def upload_resume(file: UploadFile = File(...)):
    validate_upload(file)

    file_id = str(uuid.uuid4())
    ext = Path(file.filename).suffix.lower()
    save_path = Path(settings.UPLOAD_DIR) / f"{file_id}{ext}"

    # Save uploaded file
    content = await file.read()
    if len(content) > settings.MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"File too large. Maximum: {settings.MAX_FILE_SIZE_MB}MB")

    save_path.write_bytes(content)

    # Parse text
    try:
        text = parse(save_path)
    except Exception as e:
        save_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {e}")

    if len(text) < 50:
        save_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="Could not extract sufficient text from the file.")

    word_count = len(text.split())
    return UploadResponse(
        file_id=file_id,
        filename=file.filename,
        text_preview=text[:500],
        word_count=word_count,
    )
