import json
import time
from typing import Any, Dict, List, Optional

from sarvamai.core.api_error import ApiError

from backend.services.sarvam_client import get_sarvam_client
from backend.utils.error_handler import SarvamServiceError, map_sarvam_http_error
from backend.utils.logger import get_logger, log_api_call

logger = get_logger(__name__)

SARVAM_105B_MODEL = "sarvam-105b"


def interpret_order_with_sarvam_105b(
    raw_text: str,
    catalog_products: List[Dict[str, Any]],
    source_language: str = "hi-IN",
) -> Dict[str, Any]:
    """
    Use Sarvam 105B to parse regional/code-mixed kirana order text into
    structured item candidates. Never calculates prices or GST.
    """
    if not raw_text or not raw_text.strip():
        raise SarvamServiceError(
            message="Order text cannot be empty for Sarvam 105B interpretation.",
            status_code=422,
            service="sarvam_105b",
        )

    catalog_hints = [
        f"{p['name']} (brand: {p['brand']}, pack: {p['pack_size']}, base_unit: {p['base_unit']})"
        for p in catalog_products
    ]

    system_prompt = (
        "You are an Indian FMCG kirana order parser. Extract every ordered item from the input text.\n"
        "Rules:\n"
        "1. Return ONLY valid JSON with keys: 'items' (array) and 'native_summary' (string).\n"
        "2. Each item must have: 'raw_text' (string), 'product_name' (string matching the closest catalog item if clear, else original text), "
        "'quantity' (number or null — NEVER invent missing quantities), 'unit' (one of: case, box, packet, piece, bag, bottle, jar, tube, bar, pouch, or null), "
        "'ambiguous' (boolean).\n"
        "3. Do NOT invent SKU codes, prices, stock quantities, or GST rates.\n"
        "4. Write 'native_summary' in the native script of the requested language (e.g. Devanagari for hi-IN, Tamil script for ta-IN). NEVER romanize Indic languages.\n\n"
        "Catalog reference:\n" + "\n".join(catalog_hints)
    )

    user_prompt = f"Language: {source_language}\nOrder text:\n{raw_text.strip()}"

    client = get_sarvam_client()
    t0 = time.perf_counter()

    try:
        resp = client.chat.completions(
            model=SARVAM_105B_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.1,
            max_tokens=1024,
            response_format={"type": "json_object"},
        )
        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        req_id = getattr(resp, "id", None)
        content = resp.choices[0].message.content if resp.choices else "{}"
        parsed = json.loads(content or "{}")

        items = parsed.get("items") or []
        native_summary = parsed.get("native_summary")

        log_api_call(
            service_name="sarvam_105b",
            endpoint="chat.completions",
            model=SARVAM_105B_MODEL,
            request_id=req_id,
            http_status=200,
            latency_ms=latency_ms,
            status="completed",
            metadata={"source_language": source_language, "items_extracted": len(items)},
        )

        return {
            "items": items,
            "native_summary": native_summary,
            "model": SARVAM_105B_MODEL,
            "request_id": req_id,
            "latency_ms": latency_ms,
        }
    except ApiError as api_exc:
        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        status_code = getattr(api_exc, "status_code", 500) or 500
        raw_msg = str(getattr(api_exc, "body", None) or api_exc)
        mapped = map_sarvam_http_error(status_code, raw_msg, service="sarvam_105b")
        log_api_call(
            service_name="sarvam_105b",
            endpoint="chat.completions",
            model=SARVAM_105B_MODEL,
            http_status=status_code,
            latency_ms=latency_ms,
            status="failed",
            error_message=mapped.message,
        )
        raise mapped from api_exc
    except json.JSONDecodeError as exc:
        raise SarvamServiceError(
            message=f"Sarvam 105B returned invalid JSON: {exc}",
            status_code=502,
            service="sarvam_105b",
        ) from exc
    except SarvamServiceError:
        raise
    except Exception as exc:
        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        err = SarvamServiceError(
            message=f"Unexpected Sarvam 105B error: {exc}",
            status_code=500,
            service="sarvam_105b",
        )
        log_api_call(
            service_name="sarvam_105b",
            endpoint="chat.completions",
            model=SARVAM_105B_MODEL,
            http_status=500,
            latency_ms=latency_ms,
            status="failed",
            error_message=err.message,
        )
        raise err from exc
