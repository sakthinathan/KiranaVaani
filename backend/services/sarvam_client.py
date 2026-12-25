from typing import Optional
from sarvamai import SarvamAI, AsyncSarvamAI
from backend.config import get_settings
from backend.utils.error_handler import SarvamServiceError


def get_sarvam_client(api_key: Optional[str] = None) -> SarvamAI:
    settings = get_settings()
    key = (api_key or settings.sarvam_api_key or "").strip()
    if not key or key == "your_sarvam_api_key_here":
        raise SarvamServiceError(
            message="SARVAM_API_KEY is not configured. Set it in .env or environment variables.",
            status_code=403,
            service="sarvam_client",
        )
    return SarvamAI(
        api_subscription_key=key,
        timeout=float(settings.sarvam_timeout_seconds),
    )


def get_async_sarvam_client(api_key: Optional[str] = None) -> AsyncSarvamAI:
    settings = get_settings()
    key = (api_key or settings.sarvam_api_key or "").strip()
    if not key or key == "your_sarvam_api_key_here":
        raise SarvamServiceError(
            message="SARVAM_API_KEY is not configured. Set it in .env or environment variables.",
            status_code=403,
            service="sarvam_client",
        )
    return AsyncSarvamAI(
        api_subscription_key=key,
        timeout=float(settings.sarvam_timeout_seconds),
    )
