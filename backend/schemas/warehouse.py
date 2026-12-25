from typing import Optional
from pydantic import BaseModel, Field


class WarehouseTicketCreateRequest(BaseModel):
    order_id: int
    target_language: str = Field(default="hi-IN")
    translate_notes: bool = Field(default=True)
    run_prism: bool = Field(default=False)


class WarehouseTicketStatusUpdateRequest(BaseModel):
    status: str
    distributor_id: int = Field(default=1)


class DistributorResponseRequest(BaseModel):
    distributor_id: int = Field(default=1)
    action: str = Field(..., pattern="^(accept|reject|clarify)$")
    response_text: str = Field(..., min_length=1, max_length=1000)
    translate_to_store_lang: bool = Field(default=True)
    generate_audio: bool = Field(default=False)
    speaker: Optional[str] = None
