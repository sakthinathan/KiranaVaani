from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Script text with optional Bulbul emotion/sound tags")
    language_code: str = Field(default="hi-IN", description="BCP-47 language code e.g. hi-IN, ta-IN, en-IN")
    speaker: str = Field(default="ritu_hi_customer_warm", description="Pro-compatible Bulbul speaker ID")
    output_format: str = Field(default="wav", pattern="^(wav|mp3)$")
    dict_id: Optional[str] = Field(default=None, description="Optional pronunciation dictionary ID")
    temperature: Optional[float] = Field(default=None, ge=0.0, le=2.0)
    pace: Optional[float] = Field(default=None, ge=0.5, le=2.0)
    repeat_emotion_tags: bool = Field(default=True)
    context_type: str = Field(default="tts")


class TTSChunkResult(BaseModel):
    chunk_index: int
    text: str
    char_count: int
    audio_url: str
    filename: str
    request_id: str
    warnings: Optional[Any] = None
    latency_ms: float


class TTSResponse(BaseModel):
    model: str
    language_code: str
    speaker: str
    output_format: str
    dict_id: Optional[str] = None
    chunk_count: int
    chunks: List[TTSChunkResult]
    primary_audio_url: str
    request_ids: List[str]
    warnings: List[Any]
    total_latency_ms: float


class MultiTakeRequest(BaseModel):
    text: str = Field(..., min_length=1)
    language_code: str = Field(default="hi-IN")
    speaker: str = Field(default="ritu_hi_customer_warm")
    takes: int = Field(default=2, ge=2, le=3)
    output_format: str = Field(default="wav", pattern="^(wav|mp3)$")
    dict_id: Optional[str] = None
    temperature: Optional[float] = Field(default=None, ge=0.0, le=2.0)
    pace: Optional[float] = Field(default=None, ge=0.5, le=2.0)


class MultiTakeItem(TTSResponse):
    take_number: int


class MultiTakeResponse(BaseModel):
    model: str
    takes_requested: int
    takes: List[MultiTakeItem]
