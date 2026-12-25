from typing import Any, Dict, Optional
from fastapi import HTTPException
from fastapi.responses import JSONResponse


RETRYABLE_STATUS_CODES = {429, 503, 504}
HANDLED_SARVAM_STATUS_CODES = {400, 403, 422, 429, 503, 504}


class SarvamServiceError(Exception):
    """Structured error from Sarvam API or client validation."""

    def __init__(
        self,
        message: str,
        status_code: int = 500,
        service: str = "sarvam",
        request_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.service = service
        self.request_id = request_id
        self.details = details or {}


def map_sarvam_http_error(status_code: int, raw_message: str, service: str = "bulbul") -> SarvamServiceError:
    hints = {
        400: "Bad request — check speaker, language_code, tags, or input text length (max 500 chars for Bulbul v4 Pro).",
        403: "Forbidden — verify SARVAM_API_KEY and account entitlement for this model/service.",
        422: "Validation error — verify request parameters, supported voice, or emotion/sound tags.",
        429: "Rate limit exceeded — please wait briefly and retry.",
        503: "Sarvam service temporarily unavailable — please retry shortly.",
        504: "Sarvam gateway timeout — request exceeded timeout window.",
    }
    hint = hints.get(status_code, "Unexpected Sarvam API error.")
    return SarvamServiceError(
        message=f"{hint} Detail: {raw_message}",
        status_code=status_code if status_code in HANDLED_SARVAM_STATUS_CODES else 502,
        service=service,
        details={"raw_error": raw_message, "retryable": status_code in RETRYABLE_STATUS_CODES},
    )


def sarvam_error_response(exc: SarvamServiceError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "service": exc.service,
            "status_code": exc.status_code,
            "message": exc.message,
            "request_id": exc.request_id,
            "details": exc.details,
        },
    )


def raise_http_from_sarvam(exc: SarvamServiceError) -> None:
    raise HTTPException(
        status_code=exc.status_code,
        detail={
            "error": True,
            "service": exc.service,
            "message": exc.message,
            "request_id": exc.request_id,
            "details": exc.details,
        },
    )
