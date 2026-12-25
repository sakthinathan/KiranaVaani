import sqlite3
from typing import Any, Dict, List, Optional

from backend.core.order_parser import parse_order_text_deterministic
from backend.core.pricing import calculate_line_pricing, calculate_order_totals
from backend.core.sku_matcher import load_catalog, match_sku
from backend.core.unit_converter import convert_to_base_units, normalize_unit
from backend.services.sarvam_105b import interpret_order_with_sarvam_105b


def resolve_order_items(
    conn: sqlite3.Connection,
    raw_text: Optional[str] = None,
    items_input: Optional[List[Dict[str, Any]]] = None,
    source_language: str = "hi-IN",
    use_sarvam_105b: bool = False,
) -> Dict[str, Any]:
    """
    Deterministic Order Intelligence Engine:
    1. Obtains item candidates (either from items_input, Sarvam 105B, or deterministic parser).
    2. Matches against SQLite 30-SKU catalog.
    3. Converts units deterministically using product pack config.
    4. Computes catalog pricing + GST deterministically (never via LLM).
    5. Flags insufficient inventory, unmatched/ambiguous SKUs, and missing quantities.
    """
    catalog = load_catalog(conn)
    llm_model_used: Optional[str] = None
    llm_request_id: Optional[str] = None
    native_summary: Optional[str] = None

    candidates: List[Dict[str, Any]] = []
    if items_input:
        candidates = items_input
    elif raw_text and use_sarvam_105b:
        llm_res = interpret_order_with_sarvam_105b(
            raw_text=raw_text,
            catalog_products=catalog,
            source_language=source_language,
        )
        candidates = llm_res["items"]
        native_summary = llm_res.get("native_summary")
        llm_model_used = llm_res.get("model")
        llm_request_id = llm_res.get("request_id")
    elif raw_text:
        candidates = parse_order_text_deterministic(raw_text)

    resolved_items: List[Dict[str, Any]] = []
    review_reasons: List[str] = []
    needs_manual_review = False

    for cand in candidates:
        raw_item_text = str(cand.get("raw_text") or cand.get("product_name") or "").strip()
        prod_query = str(cand.get("product_name") or raw_item_text).strip()
        explicit_sku = cand.get("sku_code")
        qty = cand.get("quantity")
        raw_unit = cand.get("unit")
        conf = cand.get("confidence")

        product, match_status, score, candidate_skus = match_sku(
            query_name=prod_query,
            catalog=catalog,
            explicit_sku_code=explicit_sku,
        )

        item_needs_review = False
        item_reasons: List[str] = []

        if product is None or match_status == "unmatched":
            item_needs_review = True
            item_reasons.append(f"Unmatched product: '{prod_query}'")
            resolved_items.append(
                {
                    "product_id": None,
                    "sku_code": None,
                    "product_name": prod_query,
                    "raw_text": raw_item_text,
                    "quantity": qty,
                    "unit": normalize_unit(raw_unit, "packet"),
                    "normalized_units": 0,
                    "unit_price": 0.0,
                    "gst_rate": 0.0,
                    "line_subtotal": 0.0,
                    "line_gst": 0.0,
                    "line_total": 0.0,
                    "stock_qty": None,
                    "insufficient_stock": False,
                    "confidence": conf if conf is not None else score,
                    "match_status": "unmatched",
                    "needs_review": True,
                    "review_reason": "; ".join(item_reasons),
                    "candidate_skus": candidate_skus,
                }
            )
            needs_manual_review = True
            review_reasons.extend(item_reasons)
            continue

        if match_status == "ambiguous":
            item_needs_review = True
            item_reasons.append(f"Ambiguous SKU match for '{prod_query}' (top candidate: {product['sku_code']})")

        norm_unit = normalize_unit(raw_unit, default_unit=product["base_unit"])
        normalized_units, unit_review, unit_reason = convert_to_base_units(
            quantity=qty,
            unit=norm_unit,
            base_unit=product["base_unit"],
            units_per_case=product["units_per_case"],
            units_per_box=product["units_per_box"],
        )

        if unit_review:
            item_needs_review = True
            if qty is None:
                match_status = "missing_quantity"
            if unit_reason:
                item_reasons.append(f"{product['name']}: {unit_reason}")

        insufficient_stock = normalized_units > product["stock_qty"]
        if insufficient_stock:
            item_needs_review = True
            item_reasons.append(
                f"{product['name']}: requested {normalized_units} {product['base_unit']}(s), "
                f"only {product['stock_qty']} in stock"
            )

        pricing = calculate_line_pricing(
            normalized_units=normalized_units,
            unit_price=product["unit_price"],
            gst_rate=product["gst_rate"],
        )

        if item_needs_review:
            needs_manual_review = True
            review_reasons.extend(item_reasons)

        resolved_items.append(
            {
                "product_id": product["id"],
                "sku_code": product["sku_code"],
                "product_name": product["name"],
                "raw_text": raw_item_text,
                "quantity": qty,
                "unit": norm_unit,
                "normalized_units": normalized_units,
                "unit_price": product["unit_price"],
                "gst_rate": product["gst_rate"],
                "line_subtotal": pricing["line_subtotal"],
                "line_gst": pricing["line_gst"],
                "line_total": pricing["line_total"],
                "stock_qty": product["stock_qty"],
                "insufficient_stock": insufficient_stock,
                "confidence": conf if conf is not None else score,
                "match_status": match_status,
                "needs_review": item_needs_review,
                "review_reason": "; ".join(item_reasons) if item_reasons else None,
                "candidate_skus": candidate_skus,
            }
        )

    if not resolved_items:
        needs_manual_review = True
        review_reasons.append("No order items were extracted or provided.")

    totals = calculate_order_totals(resolved_items)
    workflow_status = "NEEDS_REVIEW" if needs_manual_review else "READY_FOR_CONFIRMATION"

    return {
        "workflow_status": workflow_status,
        "needs_manual_review": needs_manual_review,
        "review_reasons": review_reasons,
        "items": resolved_items,
        "subtotal": totals["subtotal"],
        "gst_total": totals["gst_total"],
        "grand_total": totals["grand_total"],
        "native_summary": native_summary,
        "llm_model_used": llm_model_used,
        "llm_request_id": llm_request_id,
    }
