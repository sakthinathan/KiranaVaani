from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class PrismAssessRequest(BaseModel):
    store_id: int
    order_id: Optional[int] = None
    order_amount: float = Field(default=0.0, ge=0.0)
    order_notes: Optional[str] = None
    urgent_requested: bool = False


class PrismDimension(BaseModel):
    probability: Optional[float] = None
    classification: str = "pending"
    reason: str = ""


class PrismAssessResponse(BaseModel):
    id: Optional[int] = None
    store_id: int
    order_id: Optional[int] = None
    credit_risk: PrismDimension
    urgency: PrismDimension
    recommended_strategy: str
    recommended_voice: str
    recommended_emotion: Optional[str] = None
    source: str = "sarvam_prism"
    requires_human_review: bool = True
    request_id: Optional[str] = None
    latency_ms: float = 0.0
