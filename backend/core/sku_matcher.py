import re
import sqlite3
from typing import Any, Dict, List, Optional, Tuple


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s\u0900-\u097F\u0B80-\u0BFF-]", " ", text.lower())).strip()


def _tokenize(text: str) -> set[str]:
    return {t for t in _normalize(text).split() if len(t) > 1}


def load_catalog(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    rows = conn.execute("SELECT * FROM products ORDER BY id").fetchall()
    return [dict(r) for r in rows]


def match_sku(
    query_name: str,
    catalog: List[Dict[str, Any]],
    explicit_sku_code: Optional[str] = None,
) -> Tuple[Optional[Dict[str, Any]], str, float, List[Dict[str, Any]]]:
    """
    Match a product description or SKU code against the SQLite catalog.
    Returns (best_product, match_status, score, candidate_list).
    match_status is one of: 'matched', 'ambiguous', 'unmatched'.
    """
    if explicit_sku_code:
        code_norm = explicit_sku_code.strip().upper()
        for prod in catalog:
            if prod["sku_code"].upper() == code_norm:
                return prod, "matched", 1.0, []

    q_norm = _normalize(query_name)
    if not q_norm:
        return None, "unmatched", 0.0, []

    q_tokens = _tokenize(query_name)
    scored: List[Tuple[float, Dict[str, Any]]] = []

    for prod in catalog:
        name_norm = _normalize(prod["name"])
        brand_norm = _normalize(prod["brand"])
        aliases = [_normalize(a) for a in (prod.get("aliases") or "").split(",") if a.strip()]

        if q_norm == name_norm or q_norm in aliases:
            return prod, "matched", 1.0, []

        # Substring or token overlap scoring
        best_score = 0.0
        if q_norm in name_norm or any(q_norm == a for a in aliases):
            best_score = 0.92
        else:
            prod_tokens = _tokenize(prod["name"]) | _tokenize(prod["brand"]) | _tokenize(prod["pack_size"])
            for a in aliases:
                prod_tokens |= _tokenize(a)
            if q_tokens and prod_tokens:
                overlap = len(q_tokens & prod_tokens)
                union = len(q_tokens | prod_tokens)
                jaccard = overlap / union if union else 0.0
                recall = overlap / len(q_tokens)
                best_score = 0.65 * recall + 0.35 * jaccard
                if brand_norm and brand_norm in q_norm:
                    best_score = min(1.0, best_score + 0.15)

        if best_score >= 0.35:
            scored.append((round(best_score, 3), prod))

    scored.sort(key=lambda x: x[0], reverse=True)
    if not scored:
        return None, "unmatched", 0.0, []

    top_score, top_prod = scored[0]
    candidates = [
        {"sku_code": p["sku_code"], "name": p["name"], "score": s}
        for s, p in scored[:3]
    ]

    # Ambiguity check: if second candidate is very close to top candidate
    if len(scored) > 1 and (top_score - scored[1][0]) < 0.08 and top_score < 0.92:
        return top_prod, "ambiguous", top_score, candidates

    if top_score < 0.50:
        return top_prod, "ambiguous", top_score, candidates

    return top_prod, "matched", top_score, candidates
