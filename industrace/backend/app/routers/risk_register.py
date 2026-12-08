# backend/app/routers/risk_register.py
import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Asset
from app.models.risk_register import ThreatLibrary
from app.services.auth import get_current_user
from app.services.audit_decorator import audit_log_action
from app.services.rbac import require_permission
from app.config import settings
from app.services.rate_limiter import check_rate_limit_strict
from app.crud import risk_register as crud_risk_register
from app.schemas.risk_register import (
    RiskEntryCreate,
    RiskEntryUpdate,
    RiskEntryRead,
    RiskEntrySummary,
    MatrixResponse,
    SuggestRequest,
    SuggestResponse,
    RiskHistoryRead,
    BulkStatusRequest,
    BulkStatusResponse,
    BlastRadiusItem,
    BlastRadiusResponse,
    LikelihoodImpact,
    ReassessResponse,
)
from app.services.risk_register_rules import suggest_likelihood, suggest_impact
from app.services.risk_propagation import RiskPropagationService
from app.errors.exceptions import ErrorCodeException
from app.errors.error_codes import ErrorCode

router = APIRouter(
    prefix="/risk-register",
    tags=["risk_register"],
)


def _get_asset_or_404(db: Session, asset_id: uuid.UUID, tenant_id: uuid.UUID) -> Asset:
    asset = (
        db.query(Asset)
        .filter(
            Asset.id == asset_id,
            Asset.tenant_id == tenant_id,
            Asset.deleted_at == None,  # noqa: E711
        )
        .first()
    )
    if not asset:
        raise ErrorCodeException(
            status_code=404,
            error_code=ErrorCode.ASSET_NOT_FOUND,
            detail="Asset not found",
        )
    return asset


def _suggest_for_asset(db: Session, asset: Asset, tenant_id: uuid.UUID):
    asset_dict = crud_risk_register.build_asset_dict(db, asset)
    cve_ctx = crud_risk_register.get_cve_context(db, asset.id, tenant_id)
    likelihood, l_inputs = suggest_likelihood(
        asset_dict, cve_ctx["cve_max_cvss"], cve_ctx["kev_hits"]
    )
    impact, i_inputs = suggest_impact(asset_dict)
    return likelihood, impact, l_inputs, i_inputs


# ---------------------------------------------------------------------------
# Collection endpoints (registered BEFORE /{entry_id} routes on purpose)
# ---------------------------------------------------------------------------

@router.get("", response_model=List[RiskEntryRead])
def list_risk_entries(
    response: Response,
    asset_id: Optional[uuid.UUID] = Query(None),
    asset_type: Optional[str] = Query(None, description="Substring match on asset type name"),
    category: Optional[str] = Query(None, description="unauth_access|malware|firmware|network|insider|supply_chain|hw_failure|other"),
    status: Optional[str] = Query(None, description="open|in_progress|mitigated|accepted|closed|non_closed|overdue"),
    treatment: Optional[str] = Query(None, description="mitigate|accept|transfer|avoid"),
    min_inherent_score: Optional[int] = Query(None, ge=1, le=25),
    max_inherent_score: Optional[int] = Query(None, ge=1, le=25),
    likelihood: Optional[int] = Query(None, ge=1, le=5),
    impact: Optional[int] = Query(None, ge=1, le=5),
    owner_id: Optional[uuid.UUID] = Query(None),
    search: Optional[str] = Query(None, description="Substring match on title and description"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    sort_by: str = Query("created_at", description="inherent_score|impact|likelihood|due_date|created_at"),
    sort_dir: str = Query("desc", description="asc|desc"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    perm=Depends(require_permission("risk_register", 1)),
):
    """List risk register entries. Returns a bare array + X-Total-Count.

    The response stays a bare array for backward compatibility; the exact
    filtered total is exposed as X-Total-Count so pagination and view counts
    do not have to guess from a short page.
    """
    try:
        entries = crud_risk_register.get_risk_entries(
            db,
            current_user.tenant_id,
            skip=skip,
            limit=limit,
            asset_id=asset_id,
            asset_type=asset_type,
            category=category,
            status=status,
            treatment=treatment,
            min_inherent_score=min_inherent_score,
            max_inherent_score=max_inherent_score,
            likelihood=likelihood,
            impact=impact,
            owner_id=owner_id,
            search=search,
            sort_by=sort_by,
            sort_dir=sort_dir,
        )
        total = crud_risk_register.count_risk_entries(
            db,
            current_user.tenant_id,
            asset_id=asset_id,
            asset_type=asset_type,
            category=category,
            status=status,
            treatment=treatment,
            min_inherent_score=min_inherent_score,
            max_inherent_score=max_inherent_score,
            likelihood=likelihood,
            impact=impact,
            owner_id=owner_id,
            search=search,
        )
    except ValueError as e:
        raise ErrorCodeException(
            status_code=400, error_code="INVALID_INPUT", detail=str(e)
        )
    response.headers["X-Total-Count"] = str(total)
    response.headers["X-Total-Count"] = str(total)
    response.headers["Access-Control-Expose-Headers"] = "X-Total-Count"
    return crud_risk_register.enrich_entries(db, entries)


@router.post("", response_model=RiskEntryRead, status_code=201)
@audit_log_action("create", "RiskEntry")
def create_risk_entry(
    body: RiskEntryCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    request: Request = None,
    perm=Depends(require_permission("risk_register", 2)),
):
    if not check_rate_limit_strict(request, getattr(settings, "RATE_LIMIT_STRICT", "30/minute")):
        raise ErrorCodeException(
            status_code=429,
            error_code="RATE_LIMIT_EXCEEDED",
            detail="Too many requests. Please try again later.",
        )
    """
    Create a risk register entry.

    If `suggest` is true, likelihood/impact are computed via the explainable
    rules (l_inputs/i_inputs are stored). Otherwise both likelihood and
    impact are required.
    """
    asset = _get_asset_or_404(db, body.asset_id, current_user.tenant_id)

    if body.threat_id is not None:
        threat = db.query(ThreatLibrary).filter(ThreatLibrary.id == body.threat_id).first()
        if not threat:
            raise ErrorCodeException(
                status_code=400,
                error_code="INVALID_INPUT",
                detail="Threat not found in threat library",
            )

    if body.owner_id is not None:
        owner = (
            db.query(User)
            .filter(User.id == body.owner_id, User.tenant_id == current_user.tenant_id)
            .first()
        )
        if not owner:
            raise ErrorCodeException(
                status_code=400,
                error_code="INVALID_INPUT",
                detail="Owner not found in tenant",
            )

    if body.suggest:
        likelihood, impact, l_inputs, i_inputs = _suggest_for_asset(
            db, asset, current_user.tenant_id
        )
    else:
        if body.likelihood is None or body.impact is None:
            raise ErrorCodeException(
                status_code=400,
                error_code="INVALID_INPUT",
                detail="likelihood and impact are required when suggest is false",
            )
        likelihood, impact, l_inputs, i_inputs = body.likelihood, body.impact, None, None

    entry = crud_risk_register.create_risk_entry(
        db,
        asset_id=asset.id,
        tenant_id=current_user.tenant_id,
        created_by=current_user.id,
        title=body.title,
        description=body.description,
        category=body.category,
        likelihood=likelihood,
        impact=impact,
        threat_id=body.threat_id,
        existing_controls=body.existing_controls,
        residual_likelihood=body.residual_likelihood,
        residual_impact=body.residual_impact,
        treatment=body.treatment,
        owner_id=body.owner_id,
        status=body.status,
        due_date=body.due_date,
        l_inputs=l_inputs,
        i_inputs=i_inputs,
    )
    return crud_risk_register.enrich_entries(db, [entry])[0]


@router.post("/suggest", response_model=SuggestResponse)
def suggest_risk_scores(
    body: SuggestRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    perm=Depends(require_permission("risk_register", 1)),
):
    """
    Preview the explainable likelihood/impact suggestion for an asset.
    Pass `threat_id` (validated against the threat library) and/or `category`;
    both are optional and do not affect the current rules.
    """
    asset = _get_asset_or_404(db, body.asset_id, current_user.tenant_id)

    if body.threat_id is not None:
        threat = db.query(ThreatLibrary).filter(ThreatLibrary.id == body.threat_id).first()
        if not threat:
            raise ErrorCodeException(
                status_code=404,
                error_code="THREAT_NOT_FOUND",
                detail="Threat not found in threat library",
            )

    likelihood, impact, l_inputs, i_inputs = _suggest_for_asset(
        db, asset, current_user.tenant_id
    )
    return SuggestResponse(
        likelihood=likelihood,
        impact=impact,
        l_inputs=l_inputs,
        i_inputs=i_inputs,
    )


@router.get("/summary", response_model=RiskEntrySummary)
def risk_register_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    perm=Depends(require_permission("risk_register", 1)),
):
    """Aggregate counts: total/open/critical/high, by status/treatment/category, means."""
    return crud_risk_register.summary(db, current_user.tenant_id)


@router.get("/matrix", response_model=MatrixResponse)
def risk_register_matrix(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    perm=Depends(require_permission("risk_register", 1)),
):
    """5x5 likelihood x impact cell counts for non-closed entries (inherent and residual)."""
    return crud_risk_register.matrix(db, current_user.tenant_id)


@router.get("/export.csv")
@audit_log_action("export", "RiskEntry")
def export_risk_register_csv(
    asset_id: Optional[uuid.UUID] = Query(None),
    asset_type: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    treatment: Optional[str] = Query(None),
    min_inherent_score: Optional[int] = Query(None, ge=1, le=25),
    max_inherent_score: Optional[int] = Query(None, ge=1, le=25),
    likelihood: Optional[int] = Query(None, ge=1, le=5),
    impact: Optional[int] = Query(None, ge=1, le=5),
    owner_id: Optional[uuid.UUID] = Query(None),
    search: Optional[str] = Query(None),
    sort_by: str = Query("created_at", description="inherent_score|impact|likelihood|due_date|created_at"),
    sort_dir: str = Query("desc", description="asc|desc"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    perm=Depends(require_permission("risk_register", 1)),
):
    """RFC-4180 CSV export. Cells starting with =,+,-,@ are prefixed with an apostrophe."""
    try:
        entries = crud_risk_register.get_risk_entries(
            db,
            current_user.tenant_id,
            skip=0,
            limit=10000,
            asset_id=asset_id,
            asset_type=asset_type,
            category=category,
            status=status,
            treatment=treatment,
            min_inherent_score=min_inherent_score,
            max_inherent_score=max_inherent_score,
            likelihood=likelihood,
            impact=impact,
            owner_id=owner_id,
            search=search,
            sort_by=sort_by,
            sort_dir=sort_dir,
        )
    except ValueError as e:
        raise ErrorCodeException(
            status_code=400, error_code="INVALID_INPUT", detail=str(e)
        )
    csv_text = crud_risk_register.export_csv(db, entries)
    return StreamingResponse(
        iter([csv_text]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="risk-register.csv"'},
    )


@router.post("/bulk-status", response_model=BulkStatusResponse)
@audit_log_action("update", "RiskEntry")
def bulk_update_risk_status(
    body: BulkStatusRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    request: Request = None,
    perm=Depends(require_permission("risk_register", 2)),
):
    if not check_rate_limit_strict(request, getattr(settings, "RATE_LIMIT_STRICT", "30/minute")):
        raise ErrorCodeException(
            status_code=429,
            error_code="RATE_LIMIT_EXCEEDED",
            detail="Too many requests. Please try again later.",
        )
    """
    Bulk-apply `status` and/or `treatment` to risk register entries.

    Tenant-scoped: ids not belonging to the caller's tenant are silently
    skipped (counted in `skipped`, never modified). Entries where nothing
    would change are also counted as skipped. One RiskHistory row is written
    per modified entry (same {before, after} snapshot as PATCH). Returns
    {requested, updated, skipped}.
    """
    if body.status is None and body.treatment is None:
        raise ErrorCodeException(
            status_code=400,
            error_code="INVALID_INPUT",
            detail="At least one of status or treatment must be provided",
        )
    return crud_risk_register.bulk_update_status(
        db,
        ids=body.ids,
        tenant_id=current_user.tenant_id,
        status=body.status,
        treatment=body.treatment,
        changed_by=current_user.id,
    )


# ---------------------------------------------------------------------------
# Entry analysis endpoints (registered BEFORE /{entry_id} routes on purpose)
# ---------------------------------------------------------------------------

@router.get("/{entry_id}/blast-radius", response_model=BlastRadiusResponse)
def get_risk_entry_blast_radius(
    entry_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    perm=Depends(require_permission("risk_register", 1)),
):
    """
    Blast radius of the asset attached to the given entry: the assets affected
    if that asset fails, computed from the dependency graph (reverse dependency
    chain, max depth 4) via RiskPropagationService. Post-processed only — the
    propagation logic itself is not modified.
    """
    entry = crud_risk_register.get_risk_entry(db, entry_id, current_user.tenant_id)
    if not entry:
        raise ErrorCodeException(
            status_code=404,
            error_code="RISK_ENTRY_NOT_FOUND",
            detail="Risk entry not found",
        )
    asset = _get_asset_or_404(db, entry.asset_id, current_user.tenant_id)

    try:
        propagation = RiskPropagationService.calculate_risk_propagation(
            db, asset.id, current_user.tenant_id, max_depth=4
        )
    except ValueError as e:
        raise ErrorCodeException(
            status_code=400, error_code="INVALID_INPUT", detail=str(e)
        )

    propagated = propagation["propagated_risks"]
    criticality_weights = RiskPropagationService.CRITICALITY_WEIGHTS
    critical_affected = sum(
        1 for pr in propagated if pr.get("criticality") in ("high", "critical")
    )

    # Resolve asset names for dependency paths in a single query.
    hop_ids = {asset.id}
    for pr in propagated:
        dp = pr.get("dependency_path") or {}
        for key in ("from_asset_id", "to_asset_id"):
            raw = dp.get(key)
            if raw:
                try:
                    hop_ids.add(uuid.UUID(str(raw)))
                except (ValueError, TypeError, AttributeError):
                    pass
    name_by_id = {}
    if hop_ids:
        for row in db.query(Asset.id, Asset.name).filter(Asset.id.in_(hop_ids)).all():
            name_by_id[str(row[0])] = row[1]
    name_by_id[str(asset.id)] = propagation["source_asset_name"]

    by_dep_id = {}
    for pr in propagated:
        dp = pr.get("dependency_path") or {}
        dep_id = dp.get("dependency_id")
        if dep_id:
            by_dep_id[str(dep_id)] = dp

    def _path_for(pr):
        """Reconstruct [source, ..., affected asset] as a list of asset names."""
        node = pr.get("dependency_path") or {}
        ids = []
        seen = set()
        while node and node.get("from_asset_id"):
            node_dep_id = node.get("dependency_id")
            if node_dep_id:
                if node_dep_id in seen:
                    break
                seen.add(node_dep_id)
            ids.append(str(node["from_asset_id"]))
            parent_id = node.get("parent_dependency_id")
            node = by_dep_id.get(str(parent_id)) if parent_id else None
        ids.append(str(asset.id))
        ids.reverse()
        return [name_by_id.get(i, i) for i in ids]

    items = []
    for pr in propagated:
        try:
            asset_uuid = uuid.UUID(str(pr["asset_id"]))
        except (ValueError, TypeError):
            continue
        items.append(
            BlastRadiusItem(
                asset_id=asset_uuid,
                asset_name=pr.get("asset_name") or "(unknown asset)",
                risk_score=float(pr.get("current_risk_score") or 0.0),
                criticality=pr.get("criticality") or "medium",
                dependency_path=_path_for(pr),
            )
        )
    items.sort(
        key=lambda it: (criticality_weights.get(it.criticality, 0.5), it.risk_score),
        reverse=True,
    )

    return BlastRadiusResponse(
        entry_id=entry.id,
        asset_id=asset.id,
        asset_name=propagation["source_asset_name"],
        source_risk_score=float(propagation["source_risk_score"] or 0.0),
        total_affected_assets=propagation["total_affected_assets"],
        max_depth=propagation["max_propagation_depth"],
        critical_affected=critical_affected,
        top=items[:5],
    )


@router.post("/{entry_id}/reassess", response_model=ReassessResponse)
def reassess_risk_entry(
    entry_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    perm=Depends(require_permission("risk_register", 1)),
):
    """
    Read-only reassessment of the entry's likelihood/impact: recomputes the
    explainable suggestion for the entry's asset with the CURRENT asset/CVE
    state and compares it against the entry's stored values. No database
    mutation is performed.
    """
    entry = crud_risk_register.get_risk_entry(db, entry_id, current_user.tenant_id)
    if not entry:
        raise ErrorCodeException(
            status_code=404,
            error_code="RISK_ENTRY_NOT_FOUND",
            detail="Risk entry not found",
        )
    asset = _get_asset_or_404(db, entry.asset_id, current_user.tenant_id)

    likelihood, impact, l_inputs, i_inputs = _suggest_for_asset(
        db, asset, current_user.tenant_id
    )
    return ReassessResponse(
        current=LikelihoodImpact(likelihood=entry.likelihood, impact=entry.impact),
        suggested=LikelihoodImpact(likelihood=likelihood, impact=impact),
        delta=LikelihoodImpact(
            likelihood=likelihood - entry.likelihood,
            impact=impact - entry.impact,
        ),
        changed=(likelihood != entry.likelihood or impact != entry.impact),
        l_inputs=l_inputs,
        i_inputs=i_inputs,
    )


# ---------------------------------------------------------------------------
# Single-entry endpoints
# ---------------------------------------------------------------------------

@router.get("/{entry_id}", response_model=RiskEntryRead)
def get_risk_entry(
    entry_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    perm=Depends(require_permission("risk_register", 1)),
):
    entry = crud_risk_register.get_risk_entry(db, entry_id, current_user.tenant_id)
    if not entry:
        raise ErrorCodeException(
            status_code=404,
            error_code="RISK_ENTRY_NOT_FOUND",
            detail="Risk entry not found",
        )
    return crud_risk_register.enrich_entries(db, [entry])[0]


@router.patch("/{entry_id}", response_model=RiskEntryRead)
@audit_log_action("update", "RiskEntry")
def update_risk_entry(
    entry_id: uuid.UUID,
    body: RiskEntryUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    request: Request = None,
    perm=Depends(require_permission("risk_register", 2)),
):
    if not check_rate_limit_strict(request, getattr(settings, "RATE_LIMIT_STRICT", "30/minute")):
        raise ErrorCodeException(
            status_code=429,
            error_code="RATE_LIMIT_EXCEEDED",
            detail="Too many requests. Please try again later.",
        )
    entry = crud_risk_register.get_risk_entry(db, entry_id, current_user.tenant_id)
    if not entry:
        raise ErrorCodeException(
            status_code=404,
            error_code="RISK_ENTRY_NOT_FOUND",
            detail="Risk entry not found",
        )
    if body.owner_id is not None:
        owner = (
            db.query(User)
            .filter(User.id == body.owner_id, User.tenant_id == current_user.tenant_id)
            .first()
        )
        if not owner:
            raise ErrorCodeException(
                status_code=400,
                error_code="INVALID_INPUT",
                detail="Owner not found in tenant",
            )
    updates = body.model_dump(exclude_unset=True)
    try:
        entry = crud_risk_register.update_risk_entry(
            db,
            entry,
            updates,
            tenant_id=current_user.tenant_id,
            changed_by=current_user.id,
        )
    except ValueError as e:
        raise ErrorCodeException(
            status_code=400, error_code="INVALID_INPUT", detail=str(e)
        )
    return crud_risk_register.enrich_entries(db, [entry])[0]


@router.delete("/{entry_id}", status_code=204)
@audit_log_action("delete", "RiskEntry")
def delete_risk_entry(
    entry_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    request: Request = None,
    perm=Depends(require_permission("risk_register", 3)),
):
    if not check_rate_limit_strict(request, getattr(settings, "RATE_LIMIT_STRICT", "30/minute")):
        raise ErrorCodeException(
            status_code=429,
            error_code="RATE_LIMIT_EXCEEDED",
            detail="Too many requests. Please try again later.",
        )
    entry = crud_risk_register.get_risk_entry(db, entry_id, current_user.tenant_id)
    if not entry:
        raise ErrorCodeException(
            status_code=404,
            error_code="RISK_ENTRY_NOT_FOUND",
            detail="Risk entry not found",
        )
    crud_risk_register.delete_risk_entry(db, entry)


@router.get("/{entry_id}/history", response_model=List[RiskHistoryRead])
def get_risk_entry_history(
    entry_id: uuid.UUID,
    limit: int = Query(200, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    perm=Depends(require_permission("risk_register", 1)),
):
    entry = crud_risk_register.get_risk_entry(db, entry_id, current_user.tenant_id)
    if not entry:
        raise ErrorCodeException(
            status_code=404,
            error_code="RISK_ENTRY_NOT_FOUND",
            detail="Risk entry not found",
        )
    return crud_risk_register.history_for(db, entry, limit=limit)
