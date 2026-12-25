import sqlite3
import uuid
from typing import Any, Dict, List, Optional

from backend.services.bulbul import synthesize_bulbul_v4_pro
from backend.services.mayura import translate_with_mayura
from backend.services.prism import assess_store_order_with_prism
from backend.utils.error_handler import SarvamServiceError

VALID_TRANSITIONS: Dict[str, set[str]] = {
    "CREATED": {"TRANSLATED", "PENDING_REVIEW", "ACCEPTED", "REJECTED"},
    "TRANSLATED": {"PENDING_REVIEW", "ACCEPTED", "REJECTED"},
    "PENDING_REVIEW": {"ACCEPTED", "REJECTED", "TRANSLATED"},
    "ACCEPTED": {"DISPATCHED", "REJECTED"},
    "DISPATCHED": {"COMPLETED"},
    "REJECTED": set(),
    "COMPLETED": set(),
}


def get_ticket_detail(conn: sqlite3.Connection, ticket_id: int) -> Dict[str, Any]:
    row = conn.execute(
        """
        SELECT t.*, o.order_number, o.subtotal, o.gst_total, o.grand_total,
               o.raw_input_text, o.status AS order_status,
               s.name AS store_name, s.owner_name, s.city AS store_city,
               s.outstanding_balance, s.credit_limit, s.is_vip,
               d.name AS distributor_name
        FROM warehouse_tickets t
        JOIN orders o ON t.order_id = o.id
        JOIN stores s ON t.store_id = s.id
        JOIN distributors d ON t.distributor_id = d.id
        WHERE t.id = ?
        """,
        (ticket_id,),
    ).fetchone()
    if not row:
        raise SarvamServiceError(message=f"Warehouse ticket {ticket_id} not found.", status_code=404, service="warehouse")

    ticket = dict(row)
    items = conn.execute("SELECT * FROM warehouse_ticket_items WHERE ticket_id = ? ORDER BY id", (ticket_id,)).fetchall()
    responses = conn.execute("SELECT * FROM distributor_responses WHERE ticket_id = ? ORDER BY id DESC", (ticket_id,)).fetchall()
    prism = conn.execute(
        "SELECT * FROM prism_assessments WHERE order_id = ? ORDER BY id DESC LIMIT 1",
        (ticket["order_id"],),
    ).fetchone()

    ticket["items"] = [dict(i) for i in items]
    ticket["responses"] = [dict(r) for r in responses]
    ticket["prism_assessment"] = dict(prism) if prism else None
    return ticket


def create_warehouse_ticket(
    conn: sqlite3.Connection,
    order_id: int,
    target_language: str = "hi-IN",
    translate_notes: bool = True,
    run_prism: bool = False,
) -> Dict[str, Any]:
    order_row = conn.execute(
        """
        SELECT o.*, s.preferred_language AS store_language, s.name AS store_name
        FROM orders o
        JOIN stores s ON o.store_id = s.id
        WHERE o.id = ?
        """,
        (order_id,),
    ).fetchone()
    if not order_row:
        raise SarvamServiceError(message=f"Order {order_id} not found.", status_code=404, service="warehouse")
    order = dict(order_row)

    existing = conn.execute("SELECT id FROM warehouse_tickets WHERE order_id = ?", (order_id,)).fetchone()
    if existing:
        return get_ticket_detail(conn, existing["id"])

    order_items = conn.execute("SELECT * FROM order_items WHERE order_id = ? ORDER BY id", (order_id,)).fetchall()
    if not order_items:
        raise SarvamServiceError(message=f"Order {order_id} has no items.", status_code=422, service="warehouse")

    original_notes = order.get("warehouse_ticket_text") or order.get("raw_input_text") or ""
    translated_notes: Optional[str] = None
    initial_status = "CREATED"

    if translate_notes and original_notes and order["store_language"] != target_language:
        trans = translate_with_mayura(
            conn=conn,
            text=original_notes,
            source_language=order["store_language"],
            target_language=target_language,
            order_id=order_id,
            scenario="warehouse_ticket",
        )
        translated_notes = trans["translated_text"]
        initial_status = "TRANSLATED"
    elif original_notes:
        translated_notes = original_notes

    credit_status = "pending"
    urgency_level = "normal"

    if run_prism:
        prism_res = assess_store_order_with_prism(
            conn=conn,
            store_id=order["store_id"],
            order_id=order_id,
            order_amount=float(order["grand_total"]),
            order_notes=original_notes,
        )
        credit_status = prism_res["credit_risk"]["classification"]
        urgency_level = prism_res["urgency"]["classification"]
        if prism_res["requires_human_review"]:
            initial_status = "PENDING_REVIEW"
    else:
        existing_prism = conn.execute(
            "SELECT risk_classification, human_review_required FROM prism_assessments WHERE order_id = ? ORDER BY id DESC LIMIT 1",
            (order_id,),
        ).fetchone()
        if existing_prism:
            credit_status = existing_prism["risk_classification"]
            if existing_prism["human_review_required"]:
                initial_status = "PENDING_REVIEW"

    ticket_number = f"TKT-2026-{uuid.uuid4().hex[:6].upper()}"
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO warehouse_tickets (
            ticket_number, order_id, store_id, distributor_id, store_language,
            target_language, total_order_value, original_notes, translated_notes,
            credit_status, urgency_level, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            ticket_number,
            order_id,
            order["store_id"],
            order["distributor_id"],
            order["store_language"],
            target_language,
            order["grand_total"],
            original_notes,
            translated_notes,
            credit_status,
            urgency_level,
            initial_status,
        ),
    )
    ticket_id = cur.lastrowid

    for item in order_items:
        cur.execute(
            """
            INSERT INTO warehouse_ticket_items (
                ticket_id, sku_code, product_name, quantity, unit, normalized_units
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                ticket_id,
                item["sku_code"],
                item["product_name"],
                item["quantity"],
                item["unit"],
                item["normalized_units"],
            ),
        )

    return get_ticket_detail(conn, ticket_id)


def update_ticket_status(
    conn: sqlite3.Connection,
    ticket_id: int,
    new_status: str,
    distributor_id: int,
) -> Dict[str, Any]:
    ticket = get_ticket_detail(conn, ticket_id)
    if ticket["distributor_id"] != distributor_id:
        raise SarvamServiceError(
            message="Access denied: ticket belongs to a different distributor.",
            status_code=403,
            service="warehouse",
        )

    current = ticket["status"]
    target = new_status.strip().upper()
    if target == current:
        return ticket

    allowed = VALID_TRANSITIONS.get(current, set())
    if target not in allowed:
        raise SarvamServiceError(
            message=f"Invalid status transition from '{current}' to '{target}'. Allowed: {sorted(allowed)}.",
            status_code=422,
            service="warehouse",
        )

    conn.execute(
        "UPDATE warehouse_tickets SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (target, ticket_id),
    )
    return get_ticket_detail(conn, ticket_id)


def add_distributor_response(
    conn: sqlite3.Connection,
    ticket_id: int,
    distributor_id: int,
    action: str,
    response_text: str,
    translate_to_store_lang: bool = True,
    generate_audio: bool = False,
    speaker: Optional[str] = None,
) -> Dict[str, Any]:
    ticket = get_ticket_detail(conn, ticket_id)
    if ticket["distributor_id"] != distributor_id:
        raise SarvamServiceError(
            message="Access denied: ticket belongs to a different distributor.",
            status_code=403,
            service="warehouse",
        )

    store_lang = ticket["store_language"]
    dist_lang = ticket["target_language"] or "hi-IN"
    translated_reply: Optional[str] = response_text

    if translate_to_store_lang and dist_lang != store_lang:
        trans = translate_with_mayura(
            conn=conn,
            text=response_text,
            source_language=dist_lang,
            target_language=store_lang,
            order_id=ticket["order_id"],
            scenario="distributor_reply",
        )
        translated_reply = trans["translated_text"]

    audio_url: Optional[str] = None
    tts_request_id: Optional[str] = None
    if generate_audio:
        chosen_speaker = speaker or ("gokul_ta_narration" if store_lang == "ta-IN" else "ritu_hi_customer_warm")
        tts_res = synthesize_bulbul_v4_pro(
            text=translated_reply or response_text,
            language_code=store_lang,
            speaker=chosen_speaker,
            output_format="wav",
            context_type="distributor_reply",
        )
        audio_url = tts_res["primary_audio_url"]
        tts_request_id = tts_res["request_ids"][0] if tts_res["request_ids"] else None

    conn.execute(
        """
        INSERT INTO distributor_responses (
            ticket_id, distributor_id, action, response_text,
            translated_response_text, target_language, audio_url, tts_request_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            ticket_id,
            distributor_id,
            action,
            response_text,
            translated_reply,
            store_lang,
            audio_url,
            tts_request_id,
        ),
    )

    action_status_map = {
        "accept": "ACCEPTED",
        "reject": "REJECTED",
        "clarify": "PENDING_REVIEW",
    }
    next_status = action_status_map.get(action)
    if next_status and next_status in VALID_TRANSITIONS.get(ticket["status"], set()):
        conn.execute(
            "UPDATE warehouse_tickets SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (next_status, ticket_id),
        )

    return get_ticket_detail(conn, ticket_id)
