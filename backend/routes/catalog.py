from fastapi import APIRouter
from backend.database import db_session

router = APIRouter(prefix="/api/catalog", tags=["Catalog & Entities"])


@router.get("/products")
def list_products():
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM products ORDER BY id").fetchall()
        return {"products": [dict(r) for r in rows], "price_disclaimer": "Sample demo prices only, not actual market prices."}


@router.get("/stores")
def list_stores():
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM stores ORDER BY id").fetchall()
        return {"stores": [dict(r) for r in rows]}


@router.get("/distributors")
def list_distributors():
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM distributors ORDER BY id").fetchall()
        return {"distributors": [dict(r) for r in rows]}
