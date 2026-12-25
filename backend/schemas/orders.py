from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class OrderItemInput(BaseModel):
    raw_text: Optional[str] = None
    sku_code: Optional[str] = None
    product_name: str
    quantity: Optional[float] = None
    unit: Optional[str] = None
    confidence: Optional[float] = None


class OrderResolveRequest(BaseModel):
    store_id: int = Field(default=1)
    distributor_id: int = Field(default=1)
    source_type: str = Field(default="manual")
    source_language: str = Field(default="hi-IN")
    raw_text: Optional[str] = None
    items: Optional[List[OrderItemInput]] = None
    use_sarvam_105b: bool = Field(default=False)


class ResolvedOrderItem(BaseModel):
    product_id: Optional[int] = None
    sku_code: Optional[str] = None
    product_name: str
    raw_text: str
    quantity: Optional[float] = None
    unit: str
    normalized_units: int = 0
    unit_price: float = 0.0
    gst_rate: float = 0.0
    line_subtotal: float = 0.0
    line_gst: float = 0.0
    line_total: float = 0.0
    stock_qty: Optional[int] = None
    insufficient_stock: bool = False
    confidence: Optional[float] = None
    match_status: str = "matched"  # matched | ambiguous | unmatched | missing_quantity
    needs_review: bool = False
    review_reason: Optional[str] = None
    candidate_skus: List[Dict[str, Any]] = Field(default_factory=list)


class OrderResolveResponse(BaseModel):
    workflow_status: str  # RESOLVED | NEEDS_REVIEW | READY_FOR_CONFIRMATION
    needs_manual_review: bool
    review_reasons: List[str] = Field(default_factory=list)
    items: List[ResolvedOrderItem]
    subtotal: float
    gst_total: float
    grand_total: float
    native_summary: Optional[str] = None
    llm_model_used: Optional[str] = None
    llm_request_id: Optional[str] = None


class OrderCreateRequest(BaseModel):
    store_id: int
    distributor_id: int = Field(default=1)
    source_type: str = Field(default="manual")
    source_language: str = Field(default="hi-IN")
    raw_input_text: Optional[str] = None
    items: List[OrderItemInput]
    confirmed: bool = Field(default=False, description="Must be explicitly true to save as confirmed")
    idempotency_key: Optional[str] = None


class OrderUpdateRequest(BaseModel):
    items: Optional[List[OrderItemInput]] = None
    confirmed: Optional[bool] = None
    status: Optional[str] = None
