from typing import Optional
from pydantic import BaseModel, Field


class TranslateRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)
    source_language: str = Field(default="ta-IN")
    target_language: str = Field(default="hi-IN")
    order_id: Optional[int] = None
    scenario: str = Field(default="warehouse_notes")


class TranslateResponse(BaseModel):
    id: Optional[int] = None
    order_id: Optional[int] = None
    source_language: str
    target_language: str
    source_text: str
    translated_text: str
    model_used: str
    request_id: Optional[str] = None
    latency_ms: float = 0.0
    status: str = "completed"
