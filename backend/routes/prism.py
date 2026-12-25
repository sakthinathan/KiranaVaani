from fastapi import APIRouter, HTTPException
from backend.database import db_session
from backend.schemas.prism import PrismAssessRequest, PrismAssessResponse
from backend.services.prism import assess_store_order_with_prism
from backend.utils.error_handler import SarvamServiceError, raise_http_from_sarvam

router = APIRouter(prefix="/api/prism", tags=["Sarvam Prism"])


@router.post("/assess", response_model=PrismAssessResponse)
def assess_order(req: PrismAssessRequest):
    try:
        with db_session() as conn:
            return assess_store_order_with_prism(
                conn=conn,
                store_id=req.store_id,
                order_id=req.order_id,
                order_amount=req.order_amount,
                order_notes=req.order_notes,
                urgent_requested=req.urgent_requested,
            )
    except SarvamServiceError as exc:
        raise_http_from_sarvam(exc)


@router.get("/assessments/{order_id}")
def get_order_assessments(order_id: int):
    with db_session() as conn:
        rows = conn.execute(
            "SELECT * FROM prism_assessments WHERE order_id = ? ORDER BY id DESC",
            (order_id,),
        ).fetchall()
        if not rows:
            raise HTTPException(status_code=404, detail=f"No Prism assessments found for order {order_id}")
        return {"order_id": order_id, "assessments": [dict(r) for r in rows]}
