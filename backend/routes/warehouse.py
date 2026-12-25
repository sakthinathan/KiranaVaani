from typing import Optional
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Query
from backend.core.auth import AuthUser, get_current_user
from backend.core.tenant import (
    check_order_access,
    check_ticket_access,
    ensure_business_access,
    register_asset,
    resolve_distributor_id_for_user,
)
from backend.core.warehouse_ticket import (
    add_distributor_response,
    create_warehouse_ticket,
    get_ticket_detail,
    update_ticket_status,
)
from backend.database import db_session
from backend.schemas.warehouse import (
    DistributorResponseRequest,
    WarehouseTicketCreateRequest,
    WarehouseTicketStatusUpdateRequest,
)
from backend.utils.error_handler import SarvamServiceError, raise_http_from_sarvam

router = APIRouter(prefix="/api/warehouse", tags=["Warehouse Tickets"])


@router.post("/tickets")
def create_ticket(req: WarehouseTicketCreateRequest, user: AuthUser = Depends(get_current_user)):
    ensure_business_access(user)
    try:
        with db_session() as conn:
            order_row = conn.execute("SELECT store_id, distributor_id FROM orders WHERE id = ?", (req.order_id,)).fetchone()
            if order_row:
                check_order_access(dict(order_row), user)
            return create_warehouse_ticket(
                conn=conn,
                order_id=req.order_id,
                target_language=req.target_language,
                translate_notes=req.translate_notes,
                run_prism=req.run_prism,
            )
    except SarvamServiceError as exc:
        raise_http_from_sarvam(exc)


@router.get("/tickets")
def list_tickets(
    status: Optional[str] = Query(default=None),
    urgency: Optional[str] = Query(default=None),
    credit_status: Optional[str] = Query(default=None),
    distributor_id: Optional[int] = Query(default=None),
    user: AuthUser = Depends(get_current_user),
):
    ensure_business_access(user)
    query = """
        SELECT t.*, o.order_number, o.grand_total,
               s.name AS store_name, s.city AS store_city,
               d.name AS distributor_name
        FROM warehouse_tickets t
        JOIN orders o ON t.order_id = o.id
        JOIN stores s ON t.store_id = s.id
        JOIN distributors d ON t.distributor_id = d.id
        WHERE 1=1
    """
    params = []
    if user.role == "kirana":
        query += " AND t.store_id = ?"
        params.append(user.store_id)
    elif user.role == "distributor":
        query += " AND t.distributor_id = ?"
        params.append(user.distributor_id)
    elif distributor_id is not None:
        query += " AND t.distributor_id = ?"
        params.append(distributor_id)
    if status:
        query += " AND t.status = ?"
        params.append(status.upper())
    if urgency:
        query += " AND t.urgency_level = ?"
        params.append(urgency.lower())
    if credit_status:
        query += " AND t.credit_status = ?"
        params.append(credit_status.lower())
    query += " ORDER BY t.id DESC"

    with db_session() as conn:
        rows = conn.execute(query, params).fetchall()
        return {"tickets": [dict(r) for r in rows]}


@router.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: int, user: AuthUser = Depends(get_current_user)):
    try:
        with db_session() as conn:
            tkt = get_ticket_detail(conn, ticket_id)
            check_ticket_access(tkt, user)
            return tkt
    except SarvamServiceError as exc:
        raise_http_from_sarvam(exc)


@router.put("/tickets/{ticket_id}/status")
def change_ticket_status(ticket_id: int, req: WarehouseTicketStatusUpdateRequest, user: AuthUser = Depends(get_current_user)):
    if user.role not in ("distributor", "admin"):
        raise HTTPException(status_code=403, detail="Only distributors or admins can update ticket status.")
    eff_dist_id = resolve_distributor_id_for_user(user, req.distributor_id if user.role == "admin" else user.distributor_id)
    try:
        with db_session() as conn:
            return update_ticket_status(
                conn=conn,
                ticket_id=ticket_id,
                new_status=req.status,
                distributor_id=eff_dist_id,
            )
    except SarvamServiceError as exc:
        raise_http_from_sarvam(exc)


@router.post("/tickets/{ticket_id}/response")
def post_distributor_response(ticket_id: int, req: DistributorResponseRequest, user: AuthUser = Depends(get_current_user)):
    if user.role not in ("distributor", "admin"):
        raise HTTPException(status_code=403, detail="Only distributors or admins can post distributor responses.")
    eff_dist_id = resolve_distributor_id_for_user(user, req.distributor_id if user.role == "admin" else user.distributor_id)
    try:
        with db_session() as conn:
            tkt = add_distributor_response(
                conn=conn,
                ticket_id=ticket_id,
                distributor_id=eff_dist_id,
                action=req.action,
                response_text=req.response_text,
                translate_to_store_lang=req.translate_to_store_lang,
                generate_audio=req.generate_audio,
                speaker=req.speaker,
            )
            for r in tkt.get("responses", []):
                if r.get("audio_url"):
                    register_asset(Path(r["audio_url"]).name, "audio", user, conn=conn)
            return tkt
    except SarvamServiceError as exc:
        raise_http_from_sarvam(exc)
