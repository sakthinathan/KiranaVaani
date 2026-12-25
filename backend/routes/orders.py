import uuid
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException

from backend.core.auth import AuthUser, get_current_user
from backend.core.order_engine import resolve_order_items
from backend.core.tenant import check_order_access, ensure_business_access, resolve_store_id_for_user
from backend.database import db_session
from backend.schemas.orders import (
    OrderCreateRequest,
    OrderResolveRequest,
    OrderResolveResponse,
    OrderUpdateRequest,
)
from backend.utils.error_handler import SarvamServiceError, raise_http_from_sarvam

router = APIRouter(prefix="/api/orders", tags=["Orders & Intelligence"])


def _fetch_order_with_items(conn, order_id: int) -> Dict[str, Any]:
    row = conn.execute(
        """
        SELECT o.*, s.name AS store_name, s.preferred_language AS store_language,
               d.name AS distributor_name
        FROM orders o
        LEFT JOIN stores s ON o.store_id = s.id
        LEFT JOIN distributors d ON o.distributor_id = d.id
        WHERE o.id = ?
        """,
        (order_id,),
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"Order {order_id} not found")
    items = conn.execute("SELECT * FROM order_items WHERE order_id = ? ORDER BY id", (order_id,)).fetchall()
    order_dict = dict(row)
    order_dict["items"] = [dict(i) for i in items]
    return order_dict


def _build_warehouse_ticket(store_name: str, items: List[Dict[str, Any]]) -> str:
    parts = [
        f"{i['normalized_units']}x {i['product_name']} ({i['sku_code'] or 'UNMATCHED'})"
        for i in items
    ]
    return f"Store: {store_name} | " + ", ".join(parts)


@router.post("/resolve", response_model=OrderResolveResponse)
def resolve_order(req: OrderResolveRequest, user: AuthUser = Depends(get_current_user)):
    resolve_store_id_for_user(user, req.store_id)
    try:
        with db_session() as conn:
            items_dicts = [i.model_dump() for i in req.items] if req.items else None
            return resolve_order_items(
                conn=conn,
                raw_text=req.raw_text,
                items_input=items_dicts,
                source_language=req.source_language,
                use_sarvam_105b=req.use_sarvam_105b,
            )
    except SarvamServiceError as exc:
        raise_http_from_sarvam(exc)


@router.post("")
def create_order(req: OrderCreateRequest, user: AuthUser = Depends(get_current_user)):
    if not req.items:
        raise HTTPException(status_code=422, detail="Order must contain at least one item.")
    effective_store_id = resolve_store_id_for_user(user, req.store_id)

    with db_session() as conn:
        if req.idempotency_key:
            existing = conn.execute(
                "SELECT id FROM orders WHERE idempotency_key = ?",
                (req.idempotency_key,),
            ).fetchone()
            if existing:
                order = _fetch_order_with_items(conn, existing["id"])
                check_order_access(order, user)
                order["duplicate_prevented"] = True
                return order

        store = conn.execute("SELECT * FROM stores WHERE id = ?", (effective_store_id,)).fetchone()
        if not store:
            raise HTTPException(status_code=404, detail=f"Store {effective_store_id} not found")

        dist = conn.execute("SELECT * FROM distributors WHERE id = ?", (req.distributor_id,)).fetchone()
        if not dist:
            raise HTTPException(status_code=404, detail=f"Distributor {req.distributor_id} not found")

        resolved = resolve_order_items(
            conn=conn,
            items_input=[i.model_dump() for i in req.items],
            source_language=req.source_language,
            use_sarvam_105b=False,
        )

        if req.confirmed and resolved["needs_manual_review"]:
            raise HTTPException(
                status_code=422,
                detail={
                    "message": "Cannot confirm order while items require manual review.",
                    "review_reasons": resolved["review_reasons"],
                },
            )

        status = "CONFIRMED" if req.confirmed else resolved["workflow_status"]
        order_number = f"ORD-2026-{uuid.uuid4().hex[:6].upper()}"
        ticket = _build_warehouse_ticket(store["name"], resolved["items"])
        review_reason = "; ".join(resolved["review_reasons"]) if resolved["review_reasons"] else None

        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO orders (
                order_number, store_id, distributor_id, source_type, source_language,
                raw_input_text, status, subtotal, gst_total, grand_total,
                needs_manual_review, review_reason, warehouse_ticket_text, idempotency_key
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                order_number,
                effective_store_id,
                req.distributor_id,
                req.source_type,
                req.source_language,
                req.raw_input_text,
                status,
                resolved["subtotal"],
                resolved["gst_total"],
                resolved["grand_total"],
                1 if resolved["needs_manual_review"] else 0,
                review_reason,
                ticket,
                req.idempotency_key,
            ),
        )
        order_id = cur.lastrowid

        for item in resolved["items"]:
            cur.execute(
                """
                INSERT INTO order_items (
                    order_id, product_id, sku_code, product_name, raw_text,
                    quantity, unit, normalized_units, unit_price, gst_rate,
                    line_subtotal, line_gst, line_total, confidence, match_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    order_id,
                    item["product_id"],
                    item["sku_code"],
                    item["product_name"],
                    item["raw_text"],
                    item["quantity"] or 0.0,
                    item["unit"],
                    item["normalized_units"],
                    item["unit_price"],
                    item["gst_rate"],
                    item["line_subtotal"],
                    item["line_gst"],
                    item["line_total"],
                    item["confidence"],
                    item["match_status"],
                ),
            )

        return _fetch_order_with_items(conn, order_id)


@router.get("")
def list_orders(user: AuthUser = Depends(get_current_user)):
    ensure_business_access(user)
    base_sql = """
        SELECT o.*, s.name AS store_name, d.name AS distributor_name
        FROM orders o
        LEFT JOIN stores s ON o.store_id = s.id
        LEFT JOIN distributors d ON o.distributor_id = d.id
    """
    with db_session() as conn:
        if user.role == "kirana":
            rows = conn.execute(base_sql + " WHERE o.store_id = ? ORDER BY o.id DESC", (user.store_id,)).fetchall()
        elif user.role == "distributor":
            rows = conn.execute(base_sql + " WHERE o.distributor_id = ? ORDER BY o.id DESC", (user.distributor_id,)).fetchall()
        else:
            rows = conn.execute(base_sql + " ORDER BY o.id DESC").fetchall()
        return {"orders": [dict(r) for r in rows]}


@router.get("/{order_id}")
def get_order(order_id: int, user: AuthUser = Depends(get_current_user)):
    with db_session() as conn:
        order = _fetch_order_with_items(conn, order_id)
        check_order_access(order, user)
        return order


@router.put("/{order_id}")
def update_order(order_id: int, req: OrderUpdateRequest, user: AuthUser = Depends(get_current_user)):
    with db_session() as conn:
        existing = _fetch_order_with_items(conn, order_id)
        check_order_access(existing, user)
        store = conn.execute("SELECT name FROM stores WHERE id = ?", (existing["store_id"],)).fetchone()
        store_name = store["name"] if store else "Kirana Store"

        if req.items is not None:
            resolved = resolve_order_items(
                conn=conn,
                items_input=[i.model_dump() for i in req.items],
                source_language=existing["source_language"],
                use_sarvam_105b=False,
            )
            if req.confirmed and resolved["needs_manual_review"]:
                raise HTTPException(
                    status_code=422,
                    detail={
                        "message": "Cannot confirm order while items require manual review.",
                        "review_reasons": resolved["review_reasons"],
                    },
                )

            new_status = "CONFIRMED" if req.confirmed else (req.status or resolved["workflow_status"])
            ticket = _build_warehouse_ticket(store_name, resolved["items"])
            review_reason = "; ".join(resolved["review_reasons"]) if resolved["review_reasons"] else None

            conn.execute(
                """
                UPDATE orders
                SET status = ?, subtotal = ?, gst_total = ?, grand_total = ?,
                    needs_manual_review = ?, review_reason = ?, warehouse_ticket_text = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    new_status,
                    resolved["subtotal"],
                    resolved["gst_total"],
                    resolved["grand_total"],
                    1 if resolved["needs_manual_review"] else 0,
                    review_reason,
                    ticket,
                    order_id,
                ),
            )
            conn.execute("DELETE FROM order_items WHERE order_id = ?", (order_id,))
            for item in resolved["items"]:
                conn.execute(
                    """
                    INSERT INTO order_items (
                        order_id, product_id, sku_code, product_name, raw_text,
                        quantity, unit, normalized_units, unit_price, gst_rate,
                        line_subtotal, line_gst, line_total, confidence, match_status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        order_id,
                        item["product_id"],
                        item["sku_code"],
                        item["product_name"],
                        item["raw_text"],
                        item["quantity"] or 0.0,
                        item["unit"],
                        item["normalized_units"],
                        item["unit_price"],
                        item["gst_rate"],
                        item["line_subtotal"],
                        item["line_gst"],
                        item["line_total"],
                        item["confidence"],
                        item["match_status"],
                    ),
                )
        elif req.confirmed:
            if existing["needs_manual_review"]:
                raise HTTPException(
                    status_code=422,
                    detail="Cannot confirm order while needs_manual_review is set.",
                )
            conn.execute(
                "UPDATE orders SET status = 'CONFIRMED', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (order_id,),
            )

        return _fetch_order_with_items(conn, order_id)
