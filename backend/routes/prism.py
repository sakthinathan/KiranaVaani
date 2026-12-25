from fastapi import APIRouter, Depends, HTTPException
from backend.core.auth import AuthUser, get_current_user
from backend.core.tenant import check_order_access, ensure_business_access, resolve_store_id_for_user
from backend.database import db_session
from backend.schemas.prism import PrismAssessRequest, PrismAssessResponse
from backend.services.prism import assess_store_order_with_prism
from backend.utils.error_handler import SarvamServiceError, raise_http_from_sarvam

router = APIRouter(prefix="/api/prism", tags=["Sarvam Prism"])


@router.post("/assess", response_model=PrismAssessResponse)
def assess_order(req: PrismAssessRequest, user: AuthUser = Depends(get_current_user)):
    eff_store_id = resolve_store_id_for_user(user, req.store_id)
    try:
        with db_session() as conn:
            return assess_store_order_with_prism(
                conn=conn,
                store_id=eff_store_id,
                order_id=req.order_id,
                order_amount=req.order_amount,
                order_notes=req.order_notes,
                urgent_requested=req.urgent_requested,
            )
    except SarvamServiceError as exc:
        raise_http_from_sarvam(exc)


@router.get("/assessments/{order_id}")
def get_order_assessments(order_id: int, user: AuthUser = Depends(get_current_user)):
    ensure_business_access(user)
    with db_session() as conn:
        ord_row = conn.execute("SELECT store_id, distributor_id FROM orders WHERE id = ?", (order_id,)).fetchone()
        if ord_row:
            check_order_access(dict(ord_row), user)
        rows = conn.execute(
            "SELECT * FROM prism_assessments WHERE order_id = ? ORDER BY id DESC",
            (order_id,),
        ).fetchall()
        if not rows:
            raise HTTPException(status_code=404, detail=f"No Prism assessments found for order {order_id}")
        return {"order_id": order_id, "assessments": [dict(r) for r in rows]}
