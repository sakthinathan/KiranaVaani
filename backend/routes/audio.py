from fastapi import APIRouter, Depends, File, Form, UploadFile

from backend.core.auth import AuthUser, get_current_user
from backend.core.rate_limiter import enforce_ai_rate_limit
from backend.schemas.audio import AudioTranscribeResponse
from backend.services.saaras import transcribe_voice_order
from backend.utils.error_handler import SarvamServiceError, raise_http_from_sarvam

router = APIRouter(prefix="/api/audio", tags=["Saaras Speech-to-Text"])


@router.post("/transcribe", response_model=AudioTranscribeResponse, dependencies=[Depends(enforce_ai_rate_limit)])
async def transcribe_audio(
    file: UploadFile = File(...),
    language_code: str = Form(default="unknown"),
    mode: str = Form(default="codemix"),
    user: AuthUser = Depends(get_current_user),
):
    content = await file.read()
    try:
        return transcribe_voice_order(
            filename=file.filename or "voice_order.wav",
            content=content,
            content_type=file.content_type,
            language_code=language_code,
            mode=mode,
        )
    except SarvamServiceError as exc:
        raise_http_from_sarvam(exc)
