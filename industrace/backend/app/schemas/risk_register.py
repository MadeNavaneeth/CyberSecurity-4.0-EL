# backend/app/schemas/risk_register.py
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict
import uuid
from datetime import datetime, date

RISK_CATEGORY_PATTERN = "^(unauth_access|malware|firmware|network|insider|supply_chain|hw_failure|other)$"
RISK_TREATMENT_PATTERN = "^(mitigate|accept|transfer|avoid)$"
RISK_STATUS_PATTERN = "^(open|in_progress|mitigated|accepted|closed)$"


class RiskEntryBase(BaseModel):
    """Shared writable fields for a risk register entry."""
    asset_id: uuid.UUID
    threat_id: Optional[uuid.UUID] = None
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=4000)
    category: str = Field(default="other", pattern=RISK_CATEGORY_PATTERN)

    likelihood: Optional[int] = Field(default=None, ge=1, le=5)
    impact: Optional[int] = Field(default=None, ge=1, le=5)

    existing_controls: List[str] = Field(default_factory=list)

    residual_likelihood: Optional[int] = Field(default=None, ge=1, le=5)
    residual_impact: Optional[int] = Field(default=None, ge=1, le=5)

    treatment: str = Field(default="mitigate", pattern=RISK_TREATMENT_PATTERN)
    owner_id: Optional[uuid.UUID] = None
    status: str = Field(default="open", pattern=RISK_STATUS_PATTERN)
    due_date: Optional[date] = None


class RiskEntryCreate(RiskEntryBase):
    """
    Create a risk entry.

    If `suggest` is true, any provided likelihood/impact are IGNORED and the
    values are computed via the rules in app.services.risk_register_rules
    (asset CVE/KEV context is pulled from the DB by the router).
    If `suggest` is false, likelihood and impact are required.
    """
    suggest: bool = False


class BulkStatusRequest(BaseModel):
    """
    Bulk governance action for the risk register.

    Applies `status` and/or `treatment` to up to 500 entries of the caller's
    tenant in one call. At least one of `status`/`treatment` must be provided
    (enforced by the router with a 400 INVALID_INPUT error). Entries whose ids
    are not found in the caller's tenant are silently skipped.
    """

    ids: List[uuid.UUID] = Field(..., min_length=1, max_length=500)
    status: Optional[str] = Field(default=None, pattern=RISK_STATUS_PATTERN)
    treatment: Optional[str] = Field(default=None, pattern=RISK_TREATMENT_PATTERN)


class BulkStatusResponse(BaseModel):
    """Result of a bulk-status call."""

    requested: int
    updated: int
    skipped: int


class RiskEntryUpdate(BaseModel):
    """Partial update. All fields optional; only provided fields are applied."""
    asset_id: Optional[uuid.UUID] = None
    threat_id: Optional[uuid.UUID] = None
    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=4000)
    category: Optional[str] = Field(default=None, pattern=RISK_CATEGORY_PATTERN)
    likelihood: Optional[int] = Field(default=None, ge=1, le=5)
    impact: Optional[int] = Field(default=None, ge=1, le=5)
    existing_controls: Optional[List[str]] = None
    residual_likelihood: Optional[int] = Field(default=None, ge=1, le=5)
    residual_impact: Optional[int] = Field(default=None, ge=1, le=5)
    treatment: Optional[str] = Field(default=None, pattern=RISK_TREATMENT_PATTERN)
    owner_id: Optional[uuid.UUID] = None
    status: Optional[str] = Field(default=None, pattern=RISK_STATUS_PATTERN)
    due_date: Optional[date] = None


class RiskEntryRead(BaseModel):
    """Schema for reading a risk entry (list responses are bare arrays of these)."""
    id: uuid.UUID
    tenant_id: uuid.UUID
    asset_id: uuid.UUID
    threat_id: Optional[uuid.UUID] = None
    title: str
    description: Optional[str] = Field(default=None, max_length=4000)
    category: str
    likelihood: int
    impact: int
    inherent_score: int
    existing_controls: List[str] = Field(default_factory=list)
    residual_likelihood: Optional[int] = None
    residual_impact: Optional[int] = None
    residual_score: Optional[int] = None
    treatment: str
    owner_id: Optional[uuid.UUID] = None
    status: str
    due_date: Optional[date] = None
    l_inputs: Optional[Dict[str, Any]] = None
    i_inputs: Optional[Dict[str, Any]] = None
    overridden_by: Optional[uuid.UUID] = None
    created_by: Optional[uuid.UUID] = None
    created_at: datetime
    updated_at: datetime

    # Enrichment (populated by the router; None when not available)
    asset_name: Optional[str] = None
    asset_type_name: Optional[str] = None
    threat_name: Optional[str] = None
    threat_technique_id: Optional[str] = None
    owner_name: Optional[str] = None
    owner_email: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class RiskEntrySummaryMonth(BaseModel):
    """Entries created within a single calendar month (YYYY-MM)."""
    month: str
    count: int = 0


class RiskEntrySummary(BaseModel):
    """Aggregated counts for dashboards."""
    total: int
    open: int
    critical: int          # inherent_score >= 15
    high: int              # 10 <= inherent_score <= 14
    by_status: Dict[str, int]
    by_treatment: Dict[str, int]
    by_category: Dict[str, int]
    mean_inherent: Optional[float] = None
    mean_residual: Optional[float] = None
    # Additive fields (backwards compatible defaults)
    overdue: int = 0       # status != 'closed' AND due_date < today (NULL due_date excluded)
    due_30d: int = 0       # status != 'closed' AND today <= due_date <= today + 30 days
    by_month: List[RiskEntrySummaryMonth] = Field(default_factory=list)  # last 6 months incl. current


class MatrixResponse(BaseModel):
    """
    5x5 (likelihood x impact) cell counts for non-closed entries.
    Indexed as matrix[likelihood - 1][impact - 1].
    `residual` only counts entries with both residual values set.
    """
    inherent: List[List[int]]
    residual: List[List[int]]


class SuggestRequest(BaseModel):
    asset_id: uuid.UUID
    threat_id: Optional[uuid.UUID] = None
    category: Optional[str] = Field(default=None, pattern=RISK_CATEGORY_PATTERN)


class SuggestResponse(BaseModel):
    likelihood: int
    impact: int
    l_inputs: Dict[str, Any]
    i_inputs: Dict[str, Any]


class BlastRadiusItem(BaseModel):
    """A single asset affected in a blast-radius analysis."""
    asset_id: uuid.UUID
    asset_name: str
    risk_score: float
    criticality: str
    dependency_path: List[str]


class BlastRadiusResponse(BaseModel):
    """Blast radius of the asset attached to a risk register entry."""

    entry_id: uuid.UUID
    asset_id: uuid.UUID
    asset_name: str
    source_risk_score: float
    total_affected_assets: int
    max_depth: int
    critical_affected: int
    top: List[BlastRadiusItem] = Field(default_factory=list)


class LikelihoodImpact(BaseModel):
    """Likelihood/impact pair used by the reassess endpoint."""
    likelihood: int
    impact: int


class ReassessResponse(BaseModel):
    """
    Read-only reassessment of a risk register entry: compares the entry's
    current likelihood/impact against a fresh suggestion computed from the
    asset's current state (CVEs, connections, business criticality, ...).
    No database mutation is performed.
    """

    current: LikelihoodImpact
    suggested: LikelihoodImpact
    delta: LikelihoodImpact
    changed: bool
    l_inputs: Dict[str, Any]
    i_inputs: Dict[str, Any]


class RiskHistoryRead(BaseModel):
    id: uuid.UUID
    entry_id: uuid.UUID
    tenant_id: uuid.UUID
    changed_by: Optional[uuid.UUID] = None
    snapshot: Dict[str, Any]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
