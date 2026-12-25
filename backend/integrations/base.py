from typing import List, Optional
from pydantic import BaseModel


class SarvamProductSpec(BaseModel):
    id: str
    name: str
    category: str
    purpose: str
    enabled: bool
    status: str  # LIVE_VERIFIED | IMPLEMENTED_NOT_LIVE_VERIFIED | DISCOVERY | PLANNED | DISABLED
    sdk_verified: bool
    sdk_method: Optional[str] = None
    live_verified: bool = False
    planned_phase: str
    feature_flags: List[str] = []
    capabilities: List[str] = []
    docs_url: str
    known_limitations: str = ""
    service_log_key: Optional[str] = None
