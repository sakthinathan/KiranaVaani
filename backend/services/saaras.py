import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from sarvamai.core.api_error import ApiError

from backend.services.sarvam_client import get_sarvam_client
from backend.utils.error_handler import SarvamServiceError, map_sarvam_http_error
from backend.utils.logger import get_logger, log_api_call

logger = get_logger(__name__)

ALLOWED_AUDIO_EXTENSIONS = {".wav", ".mp3", ".ogg", ".opus", ".flac", ".aac", ".m4a", ".webm", ".mp4"}
MAX_AUDIO_BYTES = 25 * 1024 * 1024  # 25 MB

FMCG_KEYTERMS: List[str] = [
    "Surf Excel",
    "Parle-G",
    "Good Day",
    "Britannia",
    "Aashirvaad",
    "Tata Salt",
    "Bru Coffee",
    "Maggi",
    "Colgate",
    "Vim",
    "Fortune Oil",
    "Amul",
    "Horlicks",
    "Dettol",
]


def validate_audio_upload(filename: str, content: bytes) -> str:
    ext = Path(filename or "recording.wav").suffix.lower()
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise SarvamServiceError(
            message=f"Unsupported audio format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_AUDIO_EXTENSIONS))}.",
            status_code=400,
            service="saaras",
        )
    if not content:
        raise SarvamServiceError(
            message="Uploaded audio file is empty.",
            status_code=400,
            service="saaras",
        )
    if len(content) > MAX_AUDIO_BYTES:
        raise SarvamServiceError(
            message=f"Audio exceeds maximum size of {MAX_AUDIO_BYTES // (1024 * 1024)} MB.",
            status_code=400,
            service="saaras",
        )
    return ext


def transcribe_voice_order(
    filename: str,
    content: bytes,
    content_type: Optional[str] = None,
    language_code: str = "unknown",
    mode: str = "codemix",
    model: str = "saaras:v4",
) -> Dict[str, Any]:
    validate_audio_upload(filename, content)
    client = get_sarvam_client()
    t0 = time.perf_counter()

    try:
        kwargs: Dict[str, Any] = {
            "file": (filename or "voice_order.wav", content, content_type or "audio/wav"),
            "model": model,
            "mode": mode,
            "language_code": language_code,
        }
        if model == "saaras:v4":
            kwargs["keyterms"] = FMCG_KEYTERMS
        resp = client.speech_to_text.transcribe(**kwargs)
        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        transcript = getattr(resp, "transcript", "") or ""
        req_id = getattr(resp, "request_id", None)
        detected_lang = getattr(resp, "language_code", None) or language_code
        lang_prob = getattr(resp, "language_probability", None)

        log_api_call(
            service_name="saaras",
            endpoint="speech_to_text.transcribe",
            model=model,
            request_id=req_id,
            http_status=200,
            latency_ms=latency_ms,
            status="completed",
            metadata={"mode": mode, "language_code": detected_lang},
        )

        return {
            "transcript": transcript,
            "language_code": detected_lang,
            "language_probability": lang_prob,
            "mode": mode,
            "model": model,
            "request_id": req_id,
            "latency_ms": latency_ms,
            "status": "completed",
        }
    except ApiError as api_exc:
        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        status_code = getattr(api_exc, "status_code", 500) or 500
        raw_msg = str(getattr(api_exc, "body", None) or api_exc)
        mapped = map_sarvam_http_error(status_code, raw_msg, service="saaras")
        log_api_call(
            service_name="saaras",
            endpoint="speech_to_text.transcribe",
            model=model,
            http_status=status_code,
            latency_ms=latency_ms,
            status="failed",
            error_message=mapped.message,
        )
        raise mapped from api_exc
    except SarvamServiceError:
        raise
    except Exception as exc:
        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        err = SarvamServiceError(
            message=f"Unexpected Saaras transcription error: {exc}",
            status_code=500,
            service="saaras",
        )
        log_api_call(
            service_name="saaras",
            endpoint="speech_to_text.transcribe",
            model=model,
            http_status=500,
            latency_ms=latency_ms,
            status="failed",
            error_message=err.message,
        )
        raise err from exc
