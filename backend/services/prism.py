import json
import sqlite3
import time
from typing import Any, Dict, Optional

from sarvamai.core.api_error import ApiError

from backend.core.decision_router import route_decision
from backend.services.sarvam_client import get_sarvam_client
from backend.utils.error_handler import SarvamServiceError, map_sarvam_http_error
from backend.utils.logger import get_logger, log_api_call

logger = get_logger(__name__)

PRISM_MODEL = "sarvam-prism"


def assess_store_order_with_prism(
    conn: sqlite3.Connection,
    store_id: int,
    order_id: Optional[int] = None,
    order_amount: float = 0.0,
    order_notes: Optional[str] = None,
    urgent_requested: bool = False,
) -> Dict[str, Any]:
    store_row = conn.execute("SELECT * FROM stores WHERE id = ?", (store_id,)).fetchone()
    if not store_row:
        raise SarvamServiceError(message=f"Store {store_id} not found.", status_code=404, service="sarvam_prism")
    store = dict(store_row)

    khata_row = conn.execute(
        "SELECT COALESCE(MAX(days_overdue), 0) AS max_overdue FROM khata WHERE store_id = ?",
        (store_id,),
    ).fetchone()
    days_overdue = int(khata_row["max_overdue"]) if khata_row else 0

    state_payload = {
        "store_code": store["store_code"],
        "city": store["city"],
        "order_amount": order_amount,
        "outstanding_balance": store["outstanding_balance"],
        "credit_limit": store["credit_limit"],
        "days_overdue": days_overdue,
        "is_vip": bool(store["is_vip"]),
        "payment_terms_days": store["payment_terms_days"],
        "urgent_requested": urgent_requested,
        "order_notes": order_notes or "",
    }

    client = get_sarvam_client()
    t0 = time.perf_counter()

    try:
        resp = client.decisions.create(
            model=PRISM_MODEL,
            state=state_payload,
            questions={
                "credit_risk": {
                    "type": "choice",
                    "criteria": {
                        "low": "Low credit risk: healthy utilization and timely payments",
                        "medium": "Moderate credit risk: elevated utilization or slight delay",
                        "high": "High credit risk: near/over credit limit or overdue balance",
                    },
                },
                "order_urgency": {
                    "type": "noul",
                    "instructions": "Is this kirana order urgent based on stockout, festival demand, or immediate delivery request?",
                },
            },
        )
        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        dumped = resp.model_dump() if hasattr(resp, "model_dump") else {}
        answers = dumped.get("answers") or {}

        credit_ans = answers.get("credit_risk") or {}
        credit_choice = str(credit_ans.get("choice") or "medium").lower()
        credit_probs = credit_ans.get("probabilities") or {}
        credit_high_prob = credit_probs.get("high")
        if credit_high_prob is None:
            credit_high_prob = credit_ans.get("confidence")

        urgency_ans = answers.get("order_urgency") or {}
        urgency_prob = urgency_ans.get("noul")

        routed = route_decision(
            credit_class=credit_choice,
            credit_prob=float(credit_high_prob) if credit_high_prob is not None else None,
            urgency_prob=float(urgency_prob) if urgency_prob is not None else None,
            outstanding_balance=float(store["outstanding_balance"]),
            credit_limit=float(store["credit_limit"]),
            days_overdue=days_overdue,
            is_vip=bool(store["is_vip"]),
            urgent_requested=urgent_requested,
        )

        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO prism_assessments (
                order_id, store_id, credit_risk_prob, urgency_prob,
                risk_classification, recommended_tone, explanation,
                human_review_required, model_used, raw_response
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                order_id,
                store_id,
                float(credit_high_prob) if credit_high_prob is not None else None,
                float(urgency_prob) if urgency_prob is not None else None,
                routed["credit_classification"],
                routed["recommended_strategy"],
                routed["credit_reason"],
                1 if routed["requires_human_review"] else 0,
                PRISM_MODEL,
                json.dumps(dumped),
            ),
        )
        assessment_id = cur.lastrowid

        log_api_call(
            service_name="sarvam_prism",
            endpoint="decisions.create",
            model=PRISM_MODEL,
            http_status=200,
            latency_ms=latency_ms,
            status="completed",
            metadata={"store_id": store_id, "order_id": order_id, "credit_class": routed["credit_classification"]},
        )

        return {
            "id": assessment_id,
            "store_id": store_id,
            "order_id": order_id,
            "credit_risk": {
                "probability": float(credit_high_prob) if credit_high_prob is not None else None,
                "classification": routed["credit_classification"],
                "reason": routed["credit_reason"],
            },
            "urgency": {
                "probability": float(urgency_prob) if urgency_prob is not None else None,
                "classification": routed["urgency_classification"],
                "reason": routed["urgency_reason"],
            },
            "recommended_strategy": routed["recommended_strategy"],
            "recommended_voice": routed["recommended_voice"],
            "recommended_emotion": routed["recommended_emotion"],
            "source": "sarvam_prism",
            "requires_human_review": routed["requires_human_review"],
            "request_id": None,
            "latency_ms": latency_ms,
        }
    except ApiError as api_exc:
        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        status_code = getattr(api_exc, "status_code", 500) or 500
        raw_msg = str(getattr(api_exc, "body", None) or api_exc)
        mapped = map_sarvam_http_error(status_code, raw_msg, service="sarvam_prism")
        log_api_call(
            service_name="sarvam_prism",
            endpoint="decisions.create",
            model=PRISM_MODEL,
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
        err = SarvamServiceError(message=f"Unexpected Prism error: {exc}", status_code=500, service="sarvam_prism")
        log_api_call(
            service_name="sarvam_prism",
            endpoint="decisions.create",
            model=PRISM_MODEL,
            http_status=500,
            latency_ms=latency_ms,
            status="failed",
            error_message=err.message,
        )
        raise err from exc
