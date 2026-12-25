from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from backend.core.tts_chunker import EMOTION_TAGS, SOUND_TAGS, MAX_BULBUL_PRO_CHARS, chunk_text_for_bulbul
from backend.schemas.tts import MultiTakeRequest, MultiTakeResponse, TTSRequest, TTSResponse
from backend.services.bulbul import (
    GENERATED_AUDIO_DIR,
    PRO_VOICES,
    generate_multi_take,
    synthesize_bulbul_v4_pro,
)
from backend.utils.error_handler import SarvamServiceError, raise_http_from_sarvam

router = APIRouter(tags=["Bulbul v4 Pro TTS"])


@router.get("/api/tts/voices")
def list_pro_voices():
    return {
        "model": "bulbul:v4-pro",
        "max_chars": MAX_BULBUL_PRO_CHARS,
        "emotion_tags": list(EMOTION_TAGS),
        "sound_tags": list(SOUND_TAGS),
        "voices": PRO_VOICES,
    }


@router.post("/api/tts/preview-chunks")
def preview_chunks(req: TTSRequest):
    try:
        chunks = chunk_text_for_bulbul(
            text=req.text,
            max_chars=MAX_BULBUL_PRO_CHARS,
            repeat_emotion_tags=req.repeat_emotion_tags,
        )
        return {
            "chunk_count": len(chunks),
            "max_chars": MAX_BULBUL_PRO_CHARS,
            "chunks": [{"index": i, "text": c, "char_count": len(c)} for i, c in enumerate(chunks)],
        }
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/api/tts", response_model=TTSResponse)
def create_tts(req: TTSRequest):
    try:
        return synthesize_bulbul_v4_pro(
            text=req.text,
            language_code=req.language_code,
            speaker=req.speaker,
            output_format=req.output_format,
            dict_id=req.dict_id,
            temperature=req.temperature,
            pace=req.pace,
            repeat_emotion_tags=req.repeat_emotion_tags,
            context_type=req.context_type,
        )
    except SarvamServiceError as exc:
        raise_http_from_sarvam(exc)


@router.post("/api/tts/multi-take", response_model=MultiTakeResponse)
def create_multi_take(req: MultiTakeRequest):
    try:
        return generate_multi_take(
            text=req.text,
            language_code=req.language_code,
            speaker=req.speaker,
            takes=req.takes,
            output_format=req.output_format,
            dict_id=req.dict_id,
            temperature=req.temperature,
            pace=req.pace,
        )
    except SarvamServiceError as exc:
        raise_http_from_sarvam(exc)


@router.get("/api/audio/files/{filename}")
def serve_generated_audio(filename: str):
    safe_name = Path(filename).name
    file_path = GENERATED_AUDIO_DIR / safe_name
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Audio file not found")
    media_type = "audio/mpeg" if safe_name.endswith(".mp3") else "audio/wav"
    return FileResponse(path=file_path, media_type=media_type, filename=safe_name)
