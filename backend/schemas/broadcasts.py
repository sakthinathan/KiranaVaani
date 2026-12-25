from typing import Optional
from pydantic import BaseModel, Field


class BroadcastCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    scenario: str = Field(..., min_length=1)
    store_id: Optional[int] = None
    language_code: str = Field(default="hi-IN")
    source_language: Optional[str] = None
    speaker: str = Field(default="ishita_hi_ads_informal")
    emotion: Optional[str] = None
    script_text: str = Field(..., min_length=1)
    output_format: str = Field(default="wav", pattern="^(wav|mp3)$")
