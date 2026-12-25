import json
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from sarvamai.core.api_error import ApiError

from backend.config import get_settings
from backend.services.sarvam_client import get_sarvam_client
from backend.utils.error_handler import SarvamServiceError, map_sarvam_http_error
from backend.utils.logger import get_logger, log_api_call

logger = get_logger(__name__)

UPLOADED_DOCS_DIR = get_settings().resolved_storage_dir / "uploads"
UPLOADED_DOCS_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_DOC_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}
MAX_DOC_BYTES = 10 * 1024 * 1024  # 10 MB

KIRANA_EXTRACTION_SCHEMA = json.dumps(
    {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "raw_text": {"type": "string"},
                        "product_name": {"type": "string"},
                        "quantity": {"type": ["number", "null"]},
                        "unit": {"type": ["string", "null"]},
                        "confidence": {"type": ["number", "null"]},
                    },
                    "required": ["raw_text", "product_name"],
                },
            },
            "notes": {"type": "array", "items": {"type": "string"}},
        },
    }
)


def validate_document_upload(filename: str, content: bytes) -> str:
    ext = Path(filename or "upload.jpg").suffix.lower()
    if ext not in ALLOWED_DOC_EXTENSIONS:
        raise SarvamServiceError(
            message=f"Unsupported document format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_DOC_EXTENSIONS))}.",
            status_code=400,
            service="document_ai",
        )
    if not content:
        raise SarvamServiceError(
            message="Uploaded document file is empty.",
            status_code=400,
            service="document_ai",
        )
    if len(content) > MAX_DOC_BYTES:
        raise SarvamServiceError(
            message=f"Document exceeds maximum size of {MAX_DOC_BYTES // (1024 * 1024)} MB.",
            status_code=413 if False else 400,
            service="document_ai",
        )
    return ext


def _save_uploaded_document(content: bytes, ext: str) -> str:
    safe_name = f"doc_{uuid.uuid4().hex[:12]}{ext}"
    out_path = UPLOADED_DOCS_DIR / safe_name
    out_path.write_bytes(content)
    return safe_name


def _normalize_doc_ai_items(raw_result: Any) -> Dict[str, Any]:
    """Map actual Sarvam DocAI extract response into normalized internal schema."""
    items: List[Dict[str, Any]] = []
    notes: List[str] = []
    requires_review = False
    raw_text_parts: List[str] = []

    result_obj = raw_result
    if hasattr(raw_result, "result") and raw_result.result is not None:
        result_obj = raw_result.result
    elif hasattr(raw_result, "model_dump"):
        result_obj = raw_result.model_dump()

    if isinstance(result_obj, str):
        try:
            result_obj = json.loads(result_obj)
        except json.JSONDecodeError:
            raw_text_parts.append(result_obj)
            result_obj = {}

    if isinstance(result_obj, dict):
        raw_items = result_obj.get("items") or result_obj.get("line_items") or []
        for entry in raw_items:
            if not isinstance(entry, dict):
                continue
            raw_text = str(entry.get("raw_text") or entry.get("text") or entry.get("product_name") or "").strip()
            product_name = str(entry.get("product_name") or entry.get("name") or raw_text).strip()
            qty_val = entry.get("quantity")
            unit_val = entry.get("unit")
            conf_val = entry.get("confidence")

            needs_review = False
            if qty_val is None or qty_val == "":
                qty_num = None
                needs_review = True
            else:
                try:
                    qty_num = float(qty_val)
                    if qty_num <= 0:
                        needs_review = True
                except (TypeError, ValueError):
                    qty_num = None
                    needs_review = True

            if not product_name:
                needs_review = True

            if needs_review:
                requires_review = True

            items.append(
                {
                    "raw_text": raw_text or product_name,
                    "product_name": product_name or raw_text,
                    "quantity": qty_num,
                    "unit": str(unit_val).strip() if unit_val else None,
                    "confidence": float(conf_val) if isinstance(conf_val, (int, float)) else None,
                    "needs_review": needs_review,
                }
            )
            if raw_text:
                raw_text_parts.append(raw_text)

        raw_notes = result_obj.get("notes") or []
        if isinstance(raw_notes, list):
            notes = [str(n) for n in raw_notes if n]

    if not items:
        requires_review = True

    return {
        "items": items,
        "notes": notes,
        "requires_review": requires_review,
        "raw_text": "\n".join(raw_text_parts) if raw_text_parts else None,
    }


def extract_document_order(
    filename: str,
    content: bytes,
    content_type: Optional[str] = None,
    source_language: str = "hi-IN",
    source_type: str = "handwritten",
    poll_timeout_seconds: float = 45.0,
) -> Dict[str, Any]:
    ext = validate_document_upload(filename, content)
    saved_filename = _save_uploaded_document(content, ext)
    document_url = f"/api/documents/files/{saved_filename}"

    client = get_sarvam_client()
    t0 = time.perf_counter()
    job_id: Optional[str] = None

    try:
        start_resp = client.doc_ai.extract(
            file=[(filename or saved_filename, content, content_type or "application/octet-stream")],
            schema=KIRANA_EXTRACTION_SCHEMA,
            language=source_language,
            output_format="json",
            mode="advanced",
            instructions=(
                "Extract handwritten or printed kirana grocery order line items. "
                "Preserve original product names, quantities, and units. Never invent missing quantities."
            ),
            auto_orient=True,
        )
        job_id = getattr(start_resp, "job_id", None)
        if not job_id:
            raise SarvamServiceError(
                message="Document AI did not return a job_id.",
                status_code=502,
                service="document_ai",
            )

        deadline = time.monotonic() + poll_timeout_seconds
        status_str = getattr(start_resp, "status", "pending")
        while time.monotonic() < deadline:
            status_resp = client.doc_ai.get_status(job_id)
            status_str = str(getattr(status_resp, "status", "")).lower()
            if status_str in ("completed", "succeeded", "done"):
                break
            if status_str in ("failed", "error", "cancelled"):
                err_detail = getattr(status_resp, "error", None) or "Document AI job failed."
                raise SarvamServiceError(
                    message=f"Document AI job {job_id} failed: {err_detail}",
                    status_code=502,
                    service="document_ai",
                    request_id=job_id,
                )
            time.sleep(1.5)
        else:
            raise SarvamServiceError(
                message=f"Document AI job {job_id} timed out after {poll_timeout_seconds}s (last status: {status_str}).",
                status_code=504,
                service="document_ai",
                request_id=job_id,
            )

        results_resp = client.doc_ai.get_results(job_id, format="json")
        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        normalized = _normalize_doc_ai_items(results_resp)
        raw_dump = results_resp.model_dump() if hasattr(results_resp, "model_dump") else {"result": str(results_resp)}

        log_api_call(
            service_name="document_ai",
            endpoint="doc_ai.extract",
            model="doc_ai:advanced",
            request_id=job_id,
            http_status=200,
            latency_ms=latency_ms,
            status="completed",
            metadata={"source_language": source_language, "items_count": len(normalized["items"])},
        )

        return {
            "source_type": source_type,
            "source_language": source_language,
            "items": normalized["items"],
            "notes": normalized["notes"],
            "requires_review": normalized["requires_review"],
            "job_id": job_id,
            "document_url": document_url,
            "raw_text": normalized["raw_text"],
            "latency_ms": latency_ms,
            "raw_extraction": raw_dump,
        }

    except ApiError as api_exc:
        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        status_code = getattr(api_exc, "status_code", 500) or 500
        raw_msg = str(getattr(api_exc, "body", None) or api_exc)
        mapped = map_sarvam_http_error(status_code, raw_msg, service="document_ai")
        log_api_call(
            service_name="document_ai",
            endpoint="doc_ai.extract",
            request_id=job_id,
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
            message=f"Unexpected Document AI error: {exc}",
            status_code=500,
            service="document_ai",
            request_id=job_id,
        )
        log_api_call(
            service_name="document_ai",
            endpoint="doc_ai.extract",
            request_id=job_id,
            http_status=500,
            latency_ms=latency_ms,
            status="failed",
            error_message=err.message,
        )
        raise err from exc
