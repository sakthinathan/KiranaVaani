from typing import List, Optional
from pydantic import BaseModel, Field


class LabSessionCreateRequest(BaseModel):
    test_name: str = Field(..., min_length=1, max_length=150)
    test_category: str = Field(default="general")
    language_code: str = Field(default="hi-IN")
    speaker: str = Field(default="ritu_hi_customer_warm")
    script_text: str = Field(..., min_length=1)
    dict_id: Optional[str] = None
    takes_count: int = Field(default=2, ge=1, le=3)
    output_format: str = Field(default="wav", pattern="^(wav|mp3)$")
    temperature: Optional[float] = Field(default=None, ge=0.0, le=2.0)
    pace: Optional[float] = Field(default=None, ge=0.5, le=2.0)


class TakeRatingRequest(BaseModel):
    take_number: int = Field(..., ge=1, le=3)
    pronunciation_score: Optional[int] = Field(default=None, ge=1, le=5)
    naturalness_score: Optional[int] = Field(default=None, ge=1, le=5)
    emotion_score: Optional[int] = Field(default=None, ge=1, le=5)
    brand_score: Optional[int] = Field(default=None, ge=1, le=5)
    overall_score: Optional[int] = Field(default=None, ge=1, le=5)
    listened: bool = True
    mark_preferred: bool = False


class SessionFeedbackRequest(BaseModel):
    take_number: Optional[int] = Field(default=None, ge=1, le=3)
    comment: Optional[str] = None
    expected_behavior: Optional[str] = None
    observed_behavior: Optional[str] = None
    repro_steps: Optional[str] = None
    suggested_improvement: Optional[str] = None
    severity: str = Field(default="medium", pattern="^(low|medium|high|critical)$")


class PronunciationTestRequest(BaseModel):
    brand: Optional[str] = None
    language_code: str = Field(default="hi-IN")
    speaker: str = Field(default="ritu_hi_customer_warm")
    dict_id: Optional[str] = None
    run_paired: bool = False


class ChunkingTestRequest(BaseModel):
    custom_text: Optional[str] = None
