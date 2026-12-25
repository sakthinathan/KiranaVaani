from typing import Optional
from pydantic import BaseModel


class AudioTranscribeResponse(BaseModel):
    transcript: str
    language_code: Optional[str] = None
    language_probability: Optional[float] = None
    mode: str = "codemix"
    model: str = "saaras:v3"
    request_id: Optional[str] = None
    latency_ms: float = 0.0
    status: str = "completed"
