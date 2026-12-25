from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List


def _round2(val: Decimal) -> float:
    return float(val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def calculate_line_pricing(
    normalized_units: int,
    unit_price: float,
    gst_rate: float,
) -> Dict[str, float]:
    """Deterministic GST and line-total calculation using Decimal."""
    qty_d = Decimal(str(max(0, normalized_units)))
    price_d = Decimal(str(unit_price))
    gst_d = Decimal(str(gst_rate)) / Decimal("100")

    subtotal = qty_d * price_d
    gst_amount = subtotal * gst_d
    total = subtotal + gst_amount

    return {
        "line_subtotal": _round2(subtotal),
        "line_gst": _round2(gst_amount),
        "line_total": _round2(total),
    }


def calculate_order_totals(items: List[Dict[str, float]]) -> Dict[str, float]:
    subtotal = sum((Decimal(str(i.get("line_subtotal", 0.0))) for i in items), Decimal("0.00"))
    gst_total = sum((Decimal(str(i.get("line_gst", 0.0))) for i in items), Decimal("0.00"))
    grand_total = subtotal + gst_total
    return {
        "subtotal": _round2(subtotal),
        "gst_total": _round2(gst_total),
        "grand_total": _round2(grand_total),
    }
