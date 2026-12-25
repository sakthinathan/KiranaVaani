from fastapi import APIRouter
from backend.database import db_session
from backend.integrations.registry import SARVAM_PRODUCT_REGISTRY

router = APIRouter(prefix="/api/integrations", tags=["Sarvam Ecosystem Registry"])


@router.get("")
def list_integrations():
    with db_session() as conn:
        stats_rows = conn.execute(
            """
            SELECT service_name,
                   COUNT(*) AS total_calls,
                   SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS success_calls,
                   MAX(CASE WHEN status = 'completed' THEN created_at ELSE NULL END) AS last_success_at,
                   ROUND(AVG(latency_ms), 2) AS avg_latency_ms
            FROM api_logs
            GROUP BY service_name
            """
        ).fetchall()
        stats_map = {r["service_name"]: dict(r) for r in stats_rows}

    items = []
    for spec in SARVAM_PRODUCT_REGISTRY:
        d = spec.model_dump()
        st = stats_map.get(spec.service_log_key or "", {})
        d["metrics"] = {
            "total_calls": st.get("total_calls", 0),
            "success_calls": st.get("success_calls", 0),
            "last_success_at": st.get("last_success_at"),
            "avg_latency_ms": st.get("avg_latency_ms"),
        }
        items.append(d)
    return {"products": items, "total_count": len(items)}
