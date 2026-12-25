import base64
import json
import os
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from sarvamai.core.api_error import ApiError

from backend.config import get_settings
from backend.core.tts_chunker import MAX_BULBUL_PRO_CHARS, chunk_text_for_bulbul
from backend.database import db_session
from backend.services.sarvam_client import get_sarvam_client
from backend.utils.error_handler import SarvamServiceError, map_sarvam_http_error
from backend.utils.logger import get_logger, log_api_call

logger = get_logger(__name__)

BULBUL_PRO_MODEL = "bulbul:v4-pro"
GENERATED_AUDIO_DIR = Path(__file__).resolve().parent.parent / "samples" / "generated"
GENERATED_AUDIO_DIR.mkdir(parents=True, exist_ok=True)

# Curated Pro-compatible voices from sarvamai==0.1.54a1 SDK
PRO_VOICES: List[Dict[str, str]] = [
    {"id": "ishita_hi_ads_informal", "label": "Ishita (Hindi Ads Informal)", "language": "hi-IN", "role": "Promotions & Festive"},
    {"id": "roopa_hi_recovery", "label": "Roopa (Hindi Recovery)", "language": "hi-IN", "role": "Payment Reminders"},
    {"id": "ritu_hi_customer_warm", "label": "Ritu (Hindi Customer Warm)", "language": "hi-IN", "role": "Order Confirmation"},
    {"id": "gokul_ta_narration", "label": "Gokul (Tamil Narration)", "language": "ta-IN", "role": "Tamil Order & Alerts"},
    {"id": "nila_ta_customer", "label": "Nila (Tamil Customer)", "language": "ta-IN", "role": "Tamil Customer Care"},
    {"id": "aravind_ta_ads", "label": "Aravind (Tamil Ads)", "language": "ta-IN", "role": "Tamil Promotions"},
    {"id": "thenmozhi_ta_customer", "label": "Thenmozhi (Tamil Customer)", "language": "ta-IN", "role": "Tamil Support"},
    {"id": "ishita_enhi_customer_expressive", "label": "Ishita (En-Hi Expressive)", "language": "en-IN", "role": "Bilingual Kirana"},
    {"id": "shubh_en_ads", "label": "Shubh (English Ads)", "language": "en-IN", "role": "English Broadcast"},
]


def _save_audio_base64(b64_audio: str, output_format: str, prefix: str = "bulbul") -> str:
    ext = "mp3" if output_format.lower() == "mp3" else "wav"
    filename = f"{prefix}_{uuid.uuid4().hex[:12]}.{ext}"
    out_path = GENERATED_AUDIO_DIR / filename
    out_path.write_bytes(base64.b64decode(b64_audio))
    return filename


def _log_tts_row(
    context_type: str,
    model: str,
    language_code: str,
    speaker: str,
    text_input: str,
    chunk_index: int,
    chunk_count: int,
    dict_id: Optional[str],
    output_format: str,
    take_number: int,
    request_id: Optional[str],
    http_status: int,
    warnings: Any,
    latency_ms: float,
    error_message: Optional[str],
    audio_path: Optional[str],
) -> None:
    try:
        with db_session() as conn:
            conn.execute(
                """
                INSERT INTO tts_logs (
                    context_type, model, language_code, speaker, text_input,
                    char_count, chunk_index, chunk_count, dict_id, output_format,
                    take_number, request_id, http_status, warnings, latency_ms,
                    error_message, audio_path
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    context_type,
                    model,
                    language_code,
                    speaker,
                    text_input,
                    len(text_input),
                    chunk_index,
                    chunk_count,
                    dict_id,
                    output_format,
                    take_number,
                    request_id,
                    http_status,
                    json.dumps(warnings) if warnings is not None else None,
                    latency_ms,
                    error_message,
                    audio_path,
                ),
            )
    except Exception as exc:
        logger.warning("Failed to write tts_log: %s", exc)


def synthesize_bulbul_v4_pro(
    text: str,
    language_code: str,
    speaker: str,
    output_format: str = "wav",
    dict_id: Optional[str] = None,
    temperature: Optional[float] = None,
    pace: Optional[float] = None,
    repeat_emotion_tags: bool = True,
    context_type: str = "tts",
    take_number: int = 1,
) -> Dict[str, Any]:
    """
    Synthesize speech strictly using bulbul:v4-pro with sentence-aware <=500 char chunking.
    Never falls back to Flash.
    """
    if output_format.lower() not in ("wav", "mp3"):
        raise SarvamServiceError(
            message="Unsupported output_format. Must be 'wav' or 'mp3'.",
            status_code=400,
            service="bulbul",
        )

    try:
        chunks = chunk_text_for_bulbul(
            text=text,
            max_chars=MAX_BULBUL_PRO_CHARS,
            repeat_emotion_tags=repeat_emotion_tags,
        )
    except ValueError as exc:
        raise SarvamServiceError(message=str(exc), status_code=422, service="bulbul") from exc

    client = get_sarvam_client()
    settings = get_settings()
    effective_dict_id = (dict_id or settings.sarvam_default_dict_id or "").strip() or None
    codec = "mp3" if output_format.lower() == "mp3" else "wav"

    chunk_results: List[Dict[str, Any]] = []
    request_ids: List[str] = []
    all_warnings: List[Any] = []
    total_latency_ms = 0.0

    for idx, chunk_text in enumerate(chunks):
        kwargs: Dict[str, Any] = {
            "model": BULBUL_PRO_MODEL,
            "language_code": language_code,
            "speaker": speaker,
            "text": chunk_text,
            "output_audio_codec": codec,
        }
        if effective_dict_id:
            kwargs["dict_id"] = effective_dict_id
        if temperature is not None:
            kwargs["temperature"] = temperature
        if pace is not None:
            kwargs["pace"] = pace

        t0 = time.perf_counter()
        try:
            response = client.text_to_speech.convert(**kwargs)
            latency_ms = round((time.perf_counter() - t0) * 1000, 2)
            total_latency_ms += latency_ms

            req_id = getattr(response, "request_id", None) or ""
            warnings = getattr(response, "warnings", None)
            audios = getattr(response, "audios", None) or []

            if not audios:
                raise SarvamServiceError(
                    message="Bulbul v4 Pro returned no audio data.",
                    status_code=502,
                    service="bulbul",
                    request_id=req_id or None,
                )

            filename = _save_audio_base64(audios[0], codec, prefix=f"t{take_number}_c{idx}")
            audio_url = f"/api/audio/files/{filename}"

            if req_id:
                request_ids.append(req_id)
            if warnings:
                all_warnings.extend(warnings if isinstance(warnings, list) else [warnings])

            _log_tts_row(
                context_type=context_type,
                model=BULBUL_PRO_MODEL,
                language_code=language_code,
                speaker=speaker,
                text_input=chunk_text,
                chunk_index=idx,
                chunk_count=len(chunks),
                dict_id=effective_dict_id,
                output_format=codec,
                take_number=take_number,
                request_id=req_id,
                http_status=200,
                warnings=warnings,
                latency_ms=latency_ms,
                error_message=None,
                audio_path=filename,
            )
            log_api_call(
                service_name="bulbul_v4_pro",
                endpoint="text_to_speech.convert",
                model=BULBUL_PRO_MODEL,
                request_id=req_id,
                http_status=200,
                latency_ms=latency_ms,
                status="completed",
                metadata={"speaker": speaker, "language_code": language_code, "chunk_index": idx, "dict_id": effective_dict_id},
            )

            chunk_results.append(
                {
                    "chunk_index": idx,
                    "text": chunk_text,
                    "char_count": len(chunk_text),
                    "audio_url": audio_url,
                    "filename": filename,
                    "request_id": req_id,
                    "warnings": warnings,
                    "latency_ms": latency_ms,
                }
            )

        except ApiError as api_exc:
            latency_ms = round((time.perf_counter() - t0) * 1000, 2)
            status_code = getattr(api_exc, "status_code", 500) or 500
            raw_msg = str(getattr(api_exc, "body", None) or api_exc)
            mapped = map_sarvam_http_error(status_code, raw_msg, service="bulbul")
            _log_tts_row(
                context_type=context_type,
                model=BULBUL_PRO_MODEL,
                language_code=language_code,
                speaker=speaker,
                text_input=chunk_text,
                chunk_index=idx,
                chunk_count=len(chunks),
                dict_id=effective_dict_id,
                output_format=codec,
                take_number=take_number,
                request_id=None,
                http_status=status_code,
                warnings=None,
                latency_ms=latency_ms,
                error_message=mapped.message,
                audio_path=None,
            )
            log_api_call(
                service_name="bulbul_v4_pro",
                endpoint="text_to_speech.convert",
                model=BULBUL_PRO_MODEL,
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
                message=f"Unexpected Bulbul error: {exc}",
                status_code=500,
                service="bulbul",
            )
            _log_tts_row(
                context_type=context_type,
                model=BULBUL_PRO_MODEL,
                language_code=language_code,
                speaker=speaker,
                text_input=chunk_text,
                chunk_index=idx,
                chunk_count=len(chunks),
                dict_id=effective_dict_id,
                output_format=codec,
                take_number=take_number,
                request_id=None,
                http_status=500,
                warnings=None,
                latency_ms=latency_ms,
                error_message=err.message,
                audio_path=None,
            )
            raise err from exc

    return {
        "model": BULBUL_PRO_MODEL,
        "language_code": language_code,
        "speaker": speaker,
        "output_format": codec,
        "dict_id": effective_dict_id,
        "chunk_count": len(chunks),
        "chunks": chunk_results,
        "primary_audio_url": chunk_results[0]["audio_url"],
        "request_ids": request_ids,
        "warnings": all_warnings,
        "total_latency_ms": round(total_latency_ms, 2),
    }


def generate_multi_take(
    text: str,
    language_code: str,
    speaker: str,
    takes: int = 2,
    output_format: str = "wav",
    dict_id: Optional[str] = None,
    temperature: Optional[float] = None,
    pace: Optional[float] = None,
    context_type: str = "lab_multi_take",
) -> Dict[str, Any]:
    if takes < 2 or takes > 3:
        raise SarvamServiceError(
            message="takes must be 2 or 3 for multi-take generation.",
            status_code=422,
            service="bulbul",
        )

    take_results: List[Dict[str, Any]] = []
    for take_idx in range(1, takes + 1):
        res = synthesize_bulbul_v4_pro(
            text=text,
            language_code=language_code,
            speaker=speaker,
            output_format=output_format,
            dict_id=dict_id,
            temperature=temperature,
            pace=pace,
            context_type=context_type,
            take_number=take_idx,
        )
        take_results.append({"take_number": take_idx, **res})

    return {
        "model": BULBUL_PRO_MODEL,
        "takes_requested": takes,
        "takes": take_results,
    }
