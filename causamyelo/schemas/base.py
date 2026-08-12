from __future__ import annotations
from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, Field

class CMBaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)
    schema_version: str = "0.5.0"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
