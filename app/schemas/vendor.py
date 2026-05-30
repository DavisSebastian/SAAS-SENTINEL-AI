import uuid
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, field_validator


CriticalityLevel = Literal["critical", "high", "medium", "low"]
CriticalitySource = Literal["manual_override", "observed_usage", "heuristic"]


class VendorCreate(BaseModel):
    name: str
    category: Optional[str] = None
    website: Optional[str] = None
    status_page_url: Optional[str] = None


class VendorUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    website: Optional[str] = None
    status_page_url: Optional[str] = None


class CriticalitySet(BaseModel):
    level: CriticalityLevel


class CriticalityResponse(BaseModel):
    level: CriticalityLevel
    source: CriticalitySource
    confidence: float
    stale: bool
    updated_at: datetime

    model_config = {"from_attributes": True}


class VendorResponse(BaseModel):
    id: uuid.UUID
    name: str
    category: Optional[str]
    website: Optional[str]
    status_page_url: Optional[str]
    created_at: datetime
    updated_at: datetime
    criticality: Optional[CriticalityResponse] = None

    model_config = {"from_attributes": True}


class DependencyAdd(BaseModel):
    depends_on_id: uuid.UUID


class ImportSummary(BaseModel):
    created: int
    updated: int
    skipped: int
    skipped_rows: list[dict]
