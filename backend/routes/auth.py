from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from backend.core.auth import DEMO_USERS, AuthUser, create_access_token, get_current_user

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class DemoLoginRequest(BaseModel):
    account_id: str = "admin"


@router.post("/demo-login")
def demo_login(req: DemoLoginRequest):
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
        "user": user.model_dump(),
    }


@router.get("/me")
def get_me(user: AuthUser = Depends(get_current_user)):
    return {"user": user.model_dump()}
