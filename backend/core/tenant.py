from typing import Optional
from fastapi import HTTPException
from backend.core.auth import AuthUser
from backend.database import db_session


def ensure_business_access(user: AuthUser) -> None:
    if user.role == "tester":
        raise HTTPException(status_code=403, detail="Tester accounts cannot access business commerce records.")


def resolve_store_id_for_user(user: AuthUser, requested_store_id: Optional[int]) -> int:
    ensure_business_access(user)
    if user.role == "kirana":
        if user.store_id is None:
            raise HTTPException(status_code=403, detail="Kirana account is not bound to a store.")
        if requested_store_id is not None and requested_store_id != user.store_id:
            raise HTTPException(status_code=403, detail="Cannot access or create records for another kirana store.")
        return user.store_id
    if requested_store_id is None:
        return user.store_id or 1
    return requested_store_id


def resolve_distributor_id_for_user(user: AuthUser, requested_dist_id: Optional[int]) -> int:
    ensure_business_access(user)
    if user.role == "distributor":
        if user.distributor_id is None:
            raise HTTPException(status_code=403, detail="Distributor account is not bound to a distributor.")
        if requested_dist_id is not None and requested_dist_id != user.distributor_id:
            raise HTTPException(status_code=403, detail="Cannot access or act for another distributor.")
        return user.distributor_id
    if requested_dist_id is None:
        return user.distributor_id or 1
    return requested_dist_id


def check_order_access(order: dict, user: AuthUser) -> None:
    ensure_business_access(user)
    if user.role == "admin":
        return
    if user.role == "kirana" and order.get("store_id") != user.store_id:
        raise HTTPException(status_code=403, detail="Access denied: order belongs to another store.")
    if user.role == "distributor" and order.get("distributor_id") != user.distributor_id:
        raise HTTPException(status_code=403, detail="Access denied: order belongs to another distributor.")


def check_ticket_access(ticket: dict, user: AuthUser) -> None:
    ensure_business_access(user)
    if user.role == "admin":
        return
    if user.role == "kirana" and ticket.get("store_id") != user.store_id:
        raise HTTPException(status_code=403, detail="Access denied: ticket belongs to another store.")
    if user.role == "distributor" and ticket.get("distributor_id") != user.distributor_id:
        raise HTTPException(status_code=403, detail="Access denied: ticket belongs to another distributor.")


def register_asset(filename: str, asset_type: str, user: AuthUser, conn=None) -> None:
    sql = """
        INSERT OR IGNORE INTO uploaded_assets (filename, asset_type, owner_id, store_id, distributor_id)
        VALUES (?, ?, ?, ?, ?)
    """
    params = (filename, asset_type, user.user_id, user.store_id, user.distributor_id)
    if conn is not None:
        conn.execute(sql, params)
    else:
        with db_session() as c:
            c.execute(sql, params)


def check_asset_access(filename: str, user: AuthUser) -> None:
    if user.role == "admin":
        return
    with db_session() as conn:
        row = conn.execute("SELECT * FROM uploaded_assets WHERE filename = ?", (filename,)).fetchone()
    if not row:
        # If asset wasn't registered (e.g. legacy), only admin can access when auth is enforced
        raise HTTPException(status_code=403, detail="Access denied: asset ownership not verified.")
    asset = dict(row)
    if asset["owner_id"] == user.user_id:
        return
    if user.role == "distributor" and asset.get("distributor_id") == user.distributor_id:
        return
    if user.role == "kirana" and asset.get("store_id") == user.store_id:
        return
    raise HTTPException(status_code=403, detail="Access denied: asset belongs to another user or tenant.")
