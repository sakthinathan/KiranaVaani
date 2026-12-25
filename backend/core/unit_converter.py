from typing import Optional, Tuple

UNIT_SYNONYMS = {
    "pc": "piece",
    "pcs": "piece",
    "piece": "piece",
    "pieces": "piece",
    "nos": "piece",
    "no": "piece",
    "pkt": "packet",
    "pkts": "packet",
    "packet": "packet",
    "packets": "packet",
    "pouch": "pouch",
    "pouches": "pouch",
    "bag": "bag",
    "bags": "bag",
    "jar": "jar",
    "jars": "jar",
    "tube": "tube",
    "tubes": "tube",
    "bar": "bar",
    "bars": "bar",
    "bottle": "bottle",
    "bottles": "bottle",
    "box": "box",
    "boxes": "box",
    "bx": "box",
    "case": "case",
    "cases": "case",
    "cs": "case",
    "carton": "case",
    "cartons": "case",
    "ctn": "case",
    "kg": "kg",
    "kilo": "kg",
    "kilos": "kg",
}

BASE_UNIT_EQUIVALENTS = {"piece", "packet", "pouch", "bag", "jar", "tube", "bar", "bottle"}


def normalize_unit(raw_unit: Optional[str], default_unit: str = "packet") -> str:
    if not raw_unit:
        return default_unit
    cleaned = raw_unit.strip().lower()
    return UNIT_SYNONYMS.get(cleaned, cleaned)


def convert_to_base_units(
    quantity: Optional[float],
    unit: str,
    base_unit: str,
    units_per_case: Optional[int],
    units_per_box: Optional[int],
) -> Tuple[int, bool, Optional[str]]:
    """
    Deterministically convert (quantity, unit) to integer base units.
    Returns (normalized_units, needs_review, reason).
    Never uses arbitrary conversion factors if pack config is missing.
    """
    if quantity is None or quantity <= 0:
        return 0, True, "Missing or non-positive quantity."

    norm_u = normalize_unit(unit, default_unit=base_unit)
    norm_base = normalize_unit(base_unit, default_unit=base_unit)

    if norm_u == norm_base or (norm_u in BASE_UNIT_EQUIVALENTS and norm_base in BASE_UNIT_EQUIVALENTS and norm_u == "piece"):
        # Direct base-unit order (e.g., 5 packets of a packet item, or 5 pcs)
        return int(round(quantity)), False, None

    if norm_u == "case":
        if not units_per_case or units_per_case <= 0:
            return 0, True, "Missing units_per_case pack configuration."
        return int(round(quantity * units_per_case)), False, None

    if norm_u == "box":
        if not units_per_box or units_per_box <= 0:
            return 0, True, "Missing units_per_box pack configuration."
        return int(round(quantity * units_per_box)), False, None

    # If user ordered in generic base units (e.g. 'packet' for a 'bar' or 'tube' item)
    if norm_u in BASE_UNIT_EQUIVALENTS and norm_base in BASE_UNIT_EQUIVALENTS:
        return int(round(quantity)), False, None

    return 0, True, f"Incompatible unit '{unit}' for base unit '{base_unit}'."
