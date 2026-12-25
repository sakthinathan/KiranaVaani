from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from backend.config import get_settings
from backend.core.auth import (
    DEMO_USERS,
    AuthUser,
    create_access_token,
    get_current_user,
    revoke_token,
    verify_password,
)
from backend.database import db_session

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class LoginRequest(BaseModel):
    username: str
    password: str


class DemoLoginRequest(BaseModel):
    account_id: str = "kirana_1"


@router.post("/login")
def login(req: LoginRequest):
    with db_session() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ? AND is_active = 1",
            (req.username.strip(),),
        ).fetchone()
        if not row or not verify_password(req.password, row["password_hash"]):
            raise HTTPException(status_code=401, detail="Invalid username or password")

        user = AuthUser(
            user_id=row["username"],
            role=row["role"],
            store_id=row["store_id"],
            distributor_id=row["distributor_id"],
            token_version=int(row["token_version"]) if "token_version" in row.keys() else 1,
        )
    token = create_access_token(user)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user.model_dump(exclude={"jti"}),
    }


@router.post("/demo-login")
def demo_login(req: DemoLoginRequest):
    settings = get_settings()
    if settings.is_production or not settings.demo_mode:
        raise HTTPException(
            status_code=403,
            detail="Demo login is disabled in production. Use /api/auth/login with credentials.",
        )
    if req.account_id == "admin":
        raise HTTPException(
            status_code=403,
            detail="Unrestricted admin demo login is disabled. Use /api/auth/login with admin credentials.",
        )
    user = DEMO_USERS.get(req.account_id)
    if not user:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown demo account '{req.account_id}'. Available: {', '.join(DEMO_USERS.keys())}.",
        )
    token = create_access_token(user)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user.model_dump(exclude={"jti"}),
    }


@router.post("/logout")
def logout(user: AuthUser = Depends(get_current_user)):
    if user.jti:
        revoke_token(user.jti)
    return {"logged_out": True, "user_id": user.user_id}


@router.get("/me")
def get_me(user: AuthUser = Depends(get_current_user)):
    return {"user": user.model_dump(exclude={"jti"})}
