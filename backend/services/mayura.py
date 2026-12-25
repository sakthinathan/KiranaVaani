import re
import sqlite3
import time
from typing import Any, Dict, Optional, Tuple

from sarvamai.core.api_error import ApiError

from backend.services.sarvam_client import get_sarvam_client
from backend.utils.error_handler import SarvamServiceError, map_sarvam_http_error
from backend.utils.logger import get_logger, log_api_call

logger = get_logger(__name__)

MAYURA_MODEL = "mayura:v1"
SUPPORTED_LANGUAGES = {
    "ta-IN", "hi-IN", "en-IN", "bn-IN", "gu-IN",
    "kn-IN", "ml-IN", "mr-IN", "od-IN", "pa-IN", "te-IN",
}

# Protect SKU codes, order numbers, ticket numbers, and GSTIN/GST codes from transliteration
_PROTECTED_TOKEN_RE = re.compile(
    r"\b(?:FMCG-\d{3}|ORD-\d{4}-[A-Z0-9]+|TKT-\d{4}-[A-Z0-9]+|GSTIN\s*[A-Z0-9]+|GST)\b"
)


def _protect_codes(text: str) -> Tuple[str, Dict[str, str]]:
    mapping: Dict[str, str] = {}

    def _repl(match: re.Match) -> str:
        token = f"KVTOKEN{len(mapping)}END"
        mapping[token] = match.group(0)
        return token

    protected = _PROTECTED_TOKEN_RE.sub(_repl, text)
    return protected, mapping


def _restore_codes(text: str, mapping: Dict[str, str]) -> str:
    restored = text
    for token, original in mapping.items():
        restored = restored.replace(token, original)
    return restored


def validate_language_pair(source_language: str, target_language: str) -> None:
    if source_language not in SUPPORTED_LANGUAGES:
        raise SarvamServiceError(
            message=f"Unsupported source_language '{source_language}'. Supported: {', '.join(sorted(SUPPORTED_LANGUAGES))}.",
            status_code=400,
            service="mayura",
        )
    if target_language not in SUPPORTED_LANGUAGES:
        raise SarvamServiceError(
            message=f"Unsupported target_language '{target_language}'. Supported: {', '.join(sorted(SUPPORTED_LANGUAGES))}.",
            status_code=400,
            service="mayura",
        )


def translate_with_mayura(
    conn: sqlite3.Connection,
    text: str,
    source_language: str,
    target_language: str,
    order_id: Optional[int] = None,
    scenario: str = "warehouse_notes",
) -> Dict[str, Any]:
    cleaned = text.strip()
    if not cleaned:
        raise SarvamServiceError(message="Translation text cannot be empty.", status_code=422, service="mayura")

    validate_language_pair(source_language, target_language)

    if source_language == target_language:
        return {
            "id": None,
            "order_id": order_id,
            "source_language": source_language,
            "target_language": target_language,
            "source_text": cleaned,
            "translated_text": cleaned,
            "model_used": "passthrough",
            "request_id": None,
            "latency_ms": 0.0,
            "status": "completed",
        }

    protected_text, code_map = _protect_codes(cleaned)
    client = get_sarvam_client()
    t0 = time.perf_counter()

    try:
        resp = client.text.translate(
            input=protected_text,
            source_language_code=source_language,
            target_language_code=target_language,
            model=MAYURA_MODEL,
            mode="formal",
            output_script="fully-native",
            numerals_format="international",
        )
        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        raw_translated = getattr(resp, "translated_text", "") or ""
        translated_text = _restore_codes(raw_translated, code_map)
        req_id = getattr(resp, "request_id", None)

        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO translations (
                order_id, source_language, target_language, source_text,
                translated_text, model_used, request_id, latency_ms
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                order_id,
                source_language,
                target_language,
                cleaned,
                translated_text,
                MAYURA_MODEL,
                req_id,
                latency_ms,
            ),
        )
        trans_id = cur.lastrowid

        log_api_call(
            service_name="mayura",
            endpoint="text.translate",
            model=MAYURA_MODEL,
            request_id=req_id,
            http_status=200,
            latency_ms=latency_ms,
            status="completed",
            metadata={"source": source_language, "target": target_language, "scenario": scenario},
        )

        return {
            "id": trans_id,
            "order_id": order_id,
            "source_language": source_language,
            "target_language": target_language,
            "source_text": cleaned,
            "translated_text": translated_text,
            "model_used": MAYURA_MODEL,
            "request_id": req_id,
            "latency_ms": latency_ms,
            "status": "completed",
        }
    except ApiError as api_exc:
        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        status_code = getattr(api_exc, "status_code", 500) or 500
        raw_msg = str(getattr(api_exc, "body", None) or api_exc)
        mapped = map_sarvam_http_error(status_code, raw_msg, service="mayura")
        log_api_call(
            service_name="mayura",
            endpoint="text.translate",
            model=MAYURA_MODEL,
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
        err = SarvamServiceError(message=f"Unexpected Mayura error: {exc}", status_code=500, service="mayura")
        log_api_call(
            service_name="mayura",
            endpoint="text.translate",
            model=MAYURA_MODEL,
            http_status=500,
            latency_ms=latency_ms,
            status="failed",
            error_message=err.message,
        )
        raise err from exc
