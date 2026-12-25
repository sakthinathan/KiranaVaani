from fastapi import APIRouter, File, Form, UploadFile

from backend.schemas.audio import AudioTranscribeResponse
from backend.services.saaras import transcribe_voice_order
from backend.utils.error_handler import SarvamServiceError, raise_http_from_sarvam

router = APIRouter(prefix="/api/audio", tags=["Saaras Speech-to-Text"])


@router.post("/transcribe", response_model=AudioTranscribeResponse)
async def transcribe_audio(
    file: UploadFile = File(...),
    language_code: str = Form(default="unknown"),
    mode: str = Form(default="codemix"),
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
