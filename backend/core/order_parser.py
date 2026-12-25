import re
from typing import Any, Dict, List, Optional

_LINE_PATTERN = re.compile(
    r"^\s*(?:(\d+(?:\.\d+)?)\s*(?:x|×)?\s*)?"
    r"(?:(cases?|cartons?|ctn|boxes?|bx|packets?|pkts?|pieces?|pcs?|bags?|jars?|tubes?|bars?|bottles?|pouches?|nos?)\s+)?"
    r"(.+?)\s*$",
    re.IGNORECASE,
)

_TRAILING_QTY_PATTERN = re.compile(
    r"^(.+?)\s*[-–:]\s*(\d+(?:\.\d+)?)\s*"
    r"(cases?|cartons?|ctn|boxes?|bx|packets?|pkts?|pieces?|pcs?|bags?|jars?|tubes?|bars?|bottles?|pouches?|nos?)?\s*$",
    re.IGNORECASE,
)


def parse_order_text_deterministic(raw_text: str) -> List[Dict[str, Any]]:
    """
    Deterministic parser for structured/semi-structured order lines
    such as '2 case Surf Excel 1kg, 5 box Parle-G' or 'Surf Excel 1kg - 2 case'.
    Never invents missing quantities.
    """
    if not raw_text or not raw_text.strip():
        return []

    segments = [s.strip() for s in re.split(r"[\n,;]+", raw_text) if s.strip()]
    items: List[Dict[str, Any]] = []

    for seg in segments:
        trailing = _TRAILING_QTY_PATTERN.match(seg)
        if trailing:
            prod_name = trailing.group(1).strip()
            qty: Optional[float] = float(trailing.group(2))
            unit: Optional[str] = trailing.group(3)
            items.append(
                {
                    "raw_text": seg,
                    "product_name": prod_name,
                    "quantity": qty,
                    "unit": unit,
                }
            )
            continue

        lead = _LINE_PATTERN.match(seg)
        if lead:
            qty_str, unit_str, prod_name = lead.group(1), lead.group(2), lead.group(3).strip()
            qty = float(qty_str) if qty_str else None
            items.append(
                {
                    "raw_text": seg,
                    "product_name": prod_name,
                    "quantity": qty,
                    "unit": unit_str,
                }
            )

    return items
