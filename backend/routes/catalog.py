import json
from pathlib import Path
from fastapi import APIRouter, Depends
from backend.core.auth import AuthUser, get_current_user
from backend.core.language_matrix import LANGUAGE_CAPABILITY_MATRIX
from backend.core.tenant import ensure_business_access
from backend.database import db_session

router = APIRouter(prefix="/api/catalog", tags=["Catalog & Entities"])
SAMPLES_FILE = Path(__file__).resolve().parent.parent / "samples" / "demo_orders.json"


@router.get("/products")
def list_products():
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM products ORDER BY id").fetchall()
        return {"products": [dict(r) for r in rows], "price_disclaimer": "Sample demo prices only, not actual market prices."}


@router.get("/stores")
def list_stores(user: AuthUser = Depends(get_current_user)):
    ensure_business_access(user)
    with db_session() as conn:
        if user.role == "kirana":
            rows = conn.execute("SELECT * FROM stores WHERE id = ? ORDER BY id", (user.store_id,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM stores ORDER BY id").fetchall()
        return {"stores": [dict(r) for r in rows]}


@router.get("/distributors")
def list_distributors():
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM distributors ORDER BY id").fetchall()
        return {"distributors": [dict(r) for r in rows]}


@router.get("/samples")
def list_demo_samples():
    if not SAMPLES_FILE.exists():
        return {"samples": []}
    return json.loads(SAMPLES_FILE.read_text(encoding="utf-8"))


@router.get("/languages")
def list_language_matrix():
    return {"languages": LANGUAGE_CAPABILITY_MATRIX}
