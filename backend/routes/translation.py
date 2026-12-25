from fastapi import APIRouter, Depends, HTTPException
from backend.core.auth import AuthUser, get_current_user
from backend.core.tenant import check_order_access, ensure_business_access
from backend.database import db_session
from backend.schemas.translation import TranslateRequest, TranslateResponse
from backend.services.mayura import translate_with_mayura
from backend.utils.error_handler import SarvamServiceError, raise_http_from_sarvam

router = APIRouter(tags=["Mayura Translation"])


@router.post("/api/translate", response_model=TranslateResponse)
def translate_text(req: TranslateRequest, user: AuthUser = Depends(get_current_user)):
    ensure_business_access(user)
    try:
        with db_session() as conn:
            if req.order_id is not None:
                ord_row = conn.execute("SELECT store_id, distributor_id FROM orders WHERE id = ?", (req.order_id,)).fetchone()
                if ord_row:
                    check_order_access(dict(ord_row), user)
            return translate_with_mayura(
                conn=conn,
                text=req.text,
                source_language=req.source_language,
                target_language=req.target_language,
                order_id=req.order_id,
                scenario=req.scenario,
            )
    except SarvamServiceError as exc:
        raise_http_from_sarvam(exc)


@router.get("/api/translations/{order_id}")
def get_order_translations(order_id: int, user: AuthUser = Depends(get_current_user)):
    ensure_business_access(user)
    with db_session() as conn:
        ord_row = conn.execute("SELECT store_id, distributor_id FROM orders WHERE id = ?", (order_id,)).fetchone()
        if ord_row:
            check_order_access(dict(ord_row), user)
        rows = conn.execute(
            "SELECT * FROM translations WHERE order_id = ? ORDER BY id DESC",
            (order_id,),
        ).fetchall()
        if not rows:
            raise HTTPException(status_code=404, detail=f"No translations found for order {order_id}")
        return {"order_id": order_id, "translations": [dict(r) for r in rows]}
