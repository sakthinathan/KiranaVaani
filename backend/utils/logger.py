import json
import logging
from typing import Any, Dict, Optional
from backend.database import db_session

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


def log_api_call(
    service_name: str,
    endpoint: str,
    model: Optional[str] = None,
    request_id: Optional[str] = None,
    http_status: Optional[int] = None,
    latency_ms: Optional[float] = None,
    status: str = "completed",
    error_message: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
) -> None:
    try:
        with db_session() as conn:
            conn.execute(
                """
                INSERT INTO api_logs (
                    service_name, endpoint, model, request_id, http_status,
                    latency_ms, status, error_message, metadata
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    service_name,
                    endpoint,
                    model,
                    request_id,
                    http_status,
                    latency_ms,
                    status,
                    error_message,
                    json.dumps(metadata) if metadata else None,
                ),
            )
    except Exception as exc:
        logging.getLogger(__name__).warning("Failed to write api_log: %s", exc)
