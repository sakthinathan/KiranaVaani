import base64
import hashlib
import hmac
import json
import time
import uuid
from typing import Optional
from fastapi import Depends, HTTPException, Query, Request
from pydantic import BaseModel

from backend.config import get_settings
from backend.database import db_session


class AuthUser(BaseModel):
    user_id: str
    role: str  # kirana | distributor | tester | admin
    store_id: Optional[int] = None
    distributor_id: Optional[int] = None
    jti: Optional[str] = None


# Demo accounts never include admin!
DEMO_USERS = {
    "kirana_1": AuthUser(user_id="kirana_1", role="kirana", store_id=1),
    "kirana_2": AuthUser(user_id="kirana_2", role="kirana", store_id=2),
    "distributor_1": AuthUser(user_id="distributor_1", role="distributor", distributor_id=1),
    "distributor_2": AuthUser(user_id="distributor_2", role="distributor", distributor_id=2),
    "tester_1": AuthUser(user_id="tester_1", role="tester"),
}


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algo, salt, expected_hex = stored_hash.split("$", 2)
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000).hex()
        return hmac.compare_digest(dk, expected_hex)
    except Exception:
        return False


def create_access_token(user: AuthUser, ttl_seconds: int = 86400) -> str:
    settings = get_settings()
    jti = uuid.uuid4().hex
    payload = {
        "user_id": user.user_id,
        "role": user.role,
        "store_id": user.store_id,
        "distributor_id": user.distributor_id,
        "jti": jti,
        "exp": int(time.time()) + ttl_seconds,
    }
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    b64_payload = base64.urlsafe_b64encode(raw).decode("ascii")
    sig = hmac.new(
        settings.auth_secret_key.encode("utf-8"),
        b64_payload.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    return f"{b64_payload}.{sig}"


def decode_access_token(token: str) -> AuthUser:
    settings = get_settings()
    try:
        b64_payload, sig = token.split(".", 1)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Invalid token format") from exc

    expected_sig = hmac.new(
        settings.auth_secret_key.encode("utf-8"),
        b64_payload.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(sig, expected_sig):
        raise HTTPException(status_code=401, detail="Invalid token signature")

    try:
        data = json.loads(base64.urlsafe_b64decode(b64_payload.encode("ascii")).decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Malformed token payload") from exc

    if data.get("exp", 0) < int(time.time()):
        raise HTTPException(status_code=401, detail="Token expired")

    jti = data.get("jti")
    if jti:
        with db_session() as conn:
            revoked = conn.execute("SELECT 1 FROM revoked_tokens WHERE jti = ?", (jti,)).fetchone()
            if revoked:
                raise HTTPException(status_code=401, detail="Token has been revoked")

    return AuthUser(
        user_id=data["user_id"],
        role=data["role"],
        store_id=data.get("store_id"),
        distributor_id=data.get("distributor_id"),
        jti=jti,
    )


def revoke_token(jti: str) -> None:
    if not jti:
        return
    with db_session() as conn:
        conn.execute("INSERT OR IGNORE INTO revoked_tokens (jti) VALUES (?)", (jti,))


def get_current_user(
    request: Request,
    token: Optional[str] = Query(default=None, description="Optional auth token for media/download URLs"),
) -> AuthUser:
    auth_header = request.headers.get("Authorization", "")
    raw_token: Optional[str] = None
    if auth_header.startswith("Bearer "):
        raw_token = auth_header.removeprefix("Bearer ").strip()
    elif token:
        raw_token = token.strip()

    if raw_token:
        return decode_access_token(raw_token)

    settings = get_settings()
    if settings.auth_enforced or settings.is_production:
        raise HTTPException(status_code=401, detail="Authentication required")

    # Development fallback only when AUTH_ENFORCED=false and APP_ENV!=production
    return AuthUser(user_id="dev_admin", role="admin", store_id=1, distributor_id=1)


def require_roles(*allowed_roles: str):
    def _checker(user: AuthUser = Depends(get_current_user)) -> AuthUser:
        if user.role not in allowed_roles and user.role != "admin":
            raise HTTPException(
                status_code=403,
                detail=f"Role '{user.role}' is not authorized. Required: {', '.join(allowed_roles)}.",
            )
        return user

    return _checker
