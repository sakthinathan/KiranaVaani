from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ExtractedDocumentItem(BaseModel):
    raw_text: str
    product_name: str
    quantity: Optional[float] = None
    unit: Optional[str] = None
    confidence: Optional[float] = None
    needs_review: bool = False


class DocumentExtractResponse(BaseModel):
    source_type: str = "handwritten"
    source_language: str = "hi-IN"
    items: List[ExtractedDocumentItem] = Field(default_factory=list)
    notes: List[str] = Field(default_factory=list)
    requires_review: bool = False
    job_id: Optional[str] = None
    document_url: Optional[str] = None
    raw_text: Optional[str] = None
    latency_ms: float = 0.0
    raw_extraction: Optional[Dict[str, Any]] = None
