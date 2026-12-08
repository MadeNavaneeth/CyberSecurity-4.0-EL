# backend/app/crud/risk_register.py
import csv
import io
import uuid
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import or_, func, asc, desc
from sqlalchemy.orm import Session, joinedload

from datetime import date, timedelta

from app.models.risk_register import RiskEntry, RiskHistory, ThreatLibrary
from app.models.asset import Asset
from app.models.asset_type import AssetType
from app.models.asset_connection import AssetConnection
from app.models.vulnerability import AssetVulnerability, Vulnerability
from app.models.user import User
from app.schemas.risk_register import RiskEntryRead

SORTABLE_FIELDS = {
    "inherent_score": RiskEntry.inherent_score,
    "impact": RiskEntry.impact,
    "likelihood": RiskEntry.likelihood,
    "due_date": RiskEntry.due_date,
    "created_at": RiskEntry.created_at,
}
SORT_DIRECTIONS = {"asc", "desc"}


# ---------------------------------------------------------------------------
# Asset context helpers (shared by router + seed)
# ---------------------------------------------------------------------------

def build_asset_dict(db: Session, asset: Asset) -> Dict[str, Any]:
    """Build the plain dict consumed by app.services.risk_register_rules."""
    asset_type = getattr(asset, "asset_type", None)
    asset_type_name = asset_type.name if asset_type else None

    target = asset.security_level_target
    achieved = asset.security_level_achieved
    sl_gap = max(0, int((target or 0) - (achieved or 0))) if target else 0

    connection_count = (
        db.query(AssetConnection)
        .filter(
            or_(
                AssetConnection.parent_asset_id == asset.id,
                AssetConnection.child_asset_id == asset.id,
            )
        )
        .count()
    )

    purdue = asset.purdue_level
    try:
        purdue = float(purdue) if purdue is not None else None
    except (TypeError, ValueError):
        purdue = None

    return {
        "asset_type_name": asset_type_name,
        "asset_class": None,
        "business_criticality": asset.business_criticality,
        "purdue_level": purdue,
        "remote_access": bool(asset.remote_access),
        "remote_access_type": (asset.remote_access_type or "none"),
        "connection_count": connection_count,
        "sl_gap": sl_gap,
    }


def get_cve_context(db: Session, asset_id: uuid.UUID, tenant_id: uuid.UUID) -> Dict[str, Any]:
    """
    Return {"cve_max_cvss": float|None, "kev_hits": int} for an asset.

    kev_hits counts asset-linked vulnerabilities whose `source == 'cisa'`;
    Industrace imports CISA Known Exploited Vulnerabilities under source
    'cisa' (see app/services/vulnerability_feed.py::_parse_cisa_vulnerability).
    There is no dedicated KEV boolean flag on the vulnerability model, so this
    is a best-effort mapping; if the tenant does not ingest the CISA KEV feed,
    kev_hits will be 0.
    """
    max_cvss = (
        db.query(func.max(Vulnerability.cvss_v3_score))
        .join(AssetVulnerability, AssetVulnerability.vulnerability_id == Vulnerability.id)
        .filter(
            AssetVulnerability.asset_id == asset_id,
            AssetVulnerability.tenant_id == tenant_id,
        )
        .scalar()
    )
    kev_hits = (
        db.query(func.count(Vulnerability.id))
        .join(AssetVulnerability, AssetVulnerability.vulnerability_id == Vulnerability.id)
        .filter(
            AssetVulnerability.asset_id == asset_id,
            AssetVulnerability.tenant_id == tenant_id,
            Vulnerability.source == "cisa",
        )
        .scalar()
    ) or 0
    return {
        "cve_max_cvss": float(max_cvss) if max_cvss is not None else None,
        "kev_hits": int(kev_hits),
    }


# ---------------------------------------------------------------------------
# Serialization helpers
# ---------------------------------------------------------------------------

def serialize_entry(entry: RiskEntry) -> Dict[str, Any]:
    def _u(v):
        return str(v) if v else None

    return {
        "id": str(entry.id),
        "asset_id": str(entry.asset_id),
        "threat_id": _u(entry.threat_id),
        "title": entry.title,
        "description": entry.description,
        "category": entry.category,
        "likelihood": entry.likelihood,
        "impact": entry.impact,
        "inherent_score": entry.inherent_score,
        "existing_controls": list(entry.existing_controls or []),
        "residual_likelihood": entry.residual_likelihood,
        "residual_impact": entry.residual_impact,
        "residual_score": entry.residual_score,
        "treatment": entry.treatment,
        "owner_id": _u(entry.owner_id),
        "status": entry.status,
        "due_date": entry.due_date.isoformat() if entry.due_date else None,
        "l_inputs": entry.l_inputs,
        "i_inputs": entry.i_inputs,
        "overridden_by": _u(entry.overridden_by),
        "created_by": _u(entry.created_by),
        "created_at": entry.created_at.isoformat() if entry.created_at else None,
        "updated_at": entry.updated_at.isoformat() if entry.updated_at else None,
    }


def _append_history(
    db: Session,
    *,
    entry_id: uuid.UUID,
    tenant_id: uuid.UUID,
    changed_by: Optional[uuid.UUID],
    before: Optional[Dict[str, Any]],
    after: Optional[Dict[str, Any]],
) -> RiskHistory:
    history = RiskHistory(
        entry_id=entry_id,
        tenant_id=tenant_id,
        changed_by=changed_by,
        snapshot={"before": before, "after": after},
    )
    db.add(history)
    return history


# ---------------------------------------------------------------------------
# Reads
# ---------------------------------------------------------------------------

def get_risk_entry(
    db: Session, entry_id: uuid.UUID, tenant_id: uuid.UUID
) -> Optional[RiskEntry]:
    return (
        db.query(RiskEntry)
        .filter(RiskEntry.id == entry_id, RiskEntry.tenant_id == tenant_id)
        .first()
    )


def _overdue_risk_filters(today: date):
    return (RiskEntry.status != "closed", RiskEntry.due_date < today)


def _filtered_risk_query(
    db: Session,
    tenant_id: uuid.UUID,
    asset_id: Optional[uuid.UUID] = None,
    asset_type: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    treatment: Optional[str] = None,
    min_inherent_score: Optional[int] = None,
    max_inherent_score: Optional[int] = None,
    likelihood: Optional[int] = None,
    impact: Optional[int] = None,
    owner_id: Optional[uuid.UUID] = None,
    search: Optional[str] = None,
):
    """Single filter path shared by the list, its count header, and export."""
    query = db.query(RiskEntry).filter(RiskEntry.tenant_id == tenant_id)

    if asset_id:
        query = query.filter(RiskEntry.asset_id == asset_id)
    if asset_type:
        query = (
            query.join(Asset, RiskEntry.asset_id == Asset.id)
            .join(AssetType, Asset.asset_type_id == AssetType.id)
            .filter(AssetType.name.ilike(f"%{asset_type}%"))
        )
    if category:
        query = query.filter(RiskEntry.category == category)
    if status:
        # Alias "non_closed" maps to status != 'closed' so list/export can
        # mirror matrix semantics (matrix counts exclude closed entries).
        if status == "overdue":
            query = query.filter(*_overdue_risk_filters(date.today()))
        elif status == "non_closed":
            query = query.filter(RiskEntry.status != "closed")
        else:
            query = query.filter(RiskEntry.status == status)
    if treatment:
        query = query.filter(RiskEntry.treatment == treatment)
    if min_inherent_score is not None:
        query = query.filter(RiskEntry.inherent_score >= min_inherent_score)
    if max_inherent_score is not None:
        query = query.filter(RiskEntry.inherent_score <= max_inherent_score)
    if likelihood is not None:
        query = query.filter(RiskEntry.likelihood == likelihood)
    if impact is not None:
        query = query.filter(RiskEntry.impact == impact)
    if owner_id:
        query = query.filter(RiskEntry.owner_id == owner_id)
    if search:
        like = f"%{search}%"
        query = query.filter(
            or_(RiskEntry.title.ilike(like), RiskEntry.description.ilike(like))
        )
    return query


def get_risk_entries(
    db: Session,
    tenant_id: uuid.UUID,
    skip: int = 0,
    limit: int = 100,
    asset_id: Optional[uuid.UUID] = None,
    asset_type: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    treatment: Optional[str] = None,
    min_inherent_score: Optional[int] = None,
    max_inherent_score: Optional[int] = None,
    likelihood: Optional[int] = None,
    impact: Optional[int] = None,
    owner_id: Optional[uuid.UUID] = None,
    search: Optional[str] = None,
    sort_by: str = "created_at",
    sort_dir: str = "desc",
) -> List[RiskEntry]:
    query = _filtered_risk_query(
        db,
        tenant_id,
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

    sort_col = SORTABLE_FIELDS.get(sort_by)
    if sort_col is None:
        raise ValueError(f"Invalid sort_by '{sort_by}'. Allowed: {sorted(SORTABLE_FIELDS)}")
    direction = (sort_dir or "desc").lower()
    if direction not in SORT_DIRECTIONS:
        raise ValueError(f"Invalid sort_dir '{sort_dir}'. Allowed: asc, desc")
    order = asc(sort_col) if direction == "asc" else desc(sort_col)

    return query.order_by(order.nulls_last(), RiskEntry.id).offset(skip).limit(limit).all()


def count_risk_entries(
    db: Session,
    tenant_id: uuid.UUID,
    asset_id: Optional[uuid.UUID] = None,
    asset_type: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    treatment: Optional[str] = None,
    min_inherent_score: Optional[int] = None,
    max_inherent_score: Optional[int] = None,
    likelihood: Optional[int] = None,
    impact: Optional[int] = None,
    owner_id: Optional[uuid.UUID] = None,
    search: Optional[str] = None,
) -> int:
    """Exact number of rows matching the same filters as the list endpoint."""
    query = _filtered_risk_query(
        db,
        tenant_id,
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
    return int(query.order_by(None).count() or 0)


def enrich_entries(db: Session, entries: List[RiskEntry]) -> List[RiskEntryRead]:
    """Attach asset/threat/owner display fields to RiskEntryRead objects."""
    asset_ids = {e.asset_id for e in entries}
    threat_ids = {e.threat_id for e in entries if e.threat_id}
    owner_ids = {e.owner_id for e in entries if e.owner_id}

    assets: Dict[uuid.UUID, Asset] = {}
    if asset_ids:
        for asset in (
            db.query(Asset)
            .options(joinedload(Asset.asset_type))
            .filter(Asset.id.in_(asset_ids))
            .all()
        ):
            assets[asset.id] = asset

    threats: Dict[uuid.UUID, ThreatLibrary] = {}
    if threat_ids:
        for threat in db.query(ThreatLibrary).filter(ThreatLibrary.id.in_(threat_ids)).all():
            threats[threat.id] = threat

    owners: Dict[uuid.UUID, User] = {}
    if owner_ids:
        for user in db.query(User).filter(User.id.in_(owner_ids)).all():
            owners[user.id] = user

    result: List[RiskEntryRead] = []
    for entry in entries:
        read = RiskEntryRead.model_validate(entry)
        asset = assets.get(entry.asset_id)
        threat = threats.get(entry.threat_id) if entry.threat_id else None
        owner = owners.get(entry.owner_id) if entry.owner_id else None
        read = read.model_copy(
            update={
                "asset_name": asset.name if asset else None,
                "asset_type_name": (
                    asset.asset_type.name if asset and asset.asset_type else None
                ),
                "threat_name": threat.name if threat else None,
                "threat_technique_id": threat.technique_id if threat else None,
                "owner_name": owner.name if owner else None,
                "owner_email": owner.email if owner else None,
            }
        )
        result.append(read)
    return result


# ---------------------------------------------------------------------------
# Writes
# ---------------------------------------------------------------------------

def create_risk_entry(
    db: Session,
    *,
    asset_id: uuid.UUID,
    tenant_id: uuid.UUID,
    created_by: Optional[uuid.UUID],
    title: str,
    description: Optional[str],
    category: str,
    likelihood: int,
    impact: int,
    threat_id: Optional[uuid.UUID],
    existing_controls: Optional[List[str]],
    residual_likelihood: Optional[int],
    residual_impact: Optional[int],
    treatment: str,
    owner_id: Optional[uuid.UUID],
    status: str,
    due_date,
    l_inputs: Optional[Dict[str, Any]] = None,
    i_inputs: Optional[Dict[str, Any]] = None,
    created_at=None,
) -> RiskEntry:
    residual_score = None
    if residual_likelihood is not None and residual_impact is not None:
        residual_score = residual_likelihood * residual_impact

    entry = RiskEntry(
        tenant_id=tenant_id,
        asset_id=asset_id,
        threat_id=threat_id,
        title=title,
        description=description,
        category=category,
        likelihood=likelihood,
        impact=impact,
        inherent_score=likelihood * impact,
        existing_controls=existing_controls or [],
        residual_likelihood=residual_likelihood,
        residual_impact=residual_impact,
        residual_score=residual_score,
        treatment=treatment,
        owner_id=owner_id,
        status=status,
        due_date=due_date,
        l_inputs=l_inputs,
        i_inputs=i_inputs,
        created_by=created_by,
    )
    if created_at is not None:
        entry.created_at = created_at
        entry.updated_at = created_at
    db.add(entry)
    db.commit()
    db.refresh(entry)

    _append_history(
        db,
        entry_id=entry.id,
        tenant_id=tenant_id,
        changed_by=created_by,
        before=None,
        after=serialize_entry(entry),
    )
    db.commit()
    db.refresh(entry)
    return entry


def update_risk_entry(
    db: Session,
    entry: RiskEntry,
    updates: Dict[str, Any],
    *,
    tenant_id: uuid.UUID,
    changed_by: Optional[uuid.UUID],
) -> RiskEntry:
    before = serialize_entry(entry)

    allowed = {
        "asset_id",
        "threat_id",
        "title",
        "description",
        "category",
        "likelihood",
        "impact",
        "existing_controls",
        "residual_likelihood",
        "residual_impact",
        "treatment",
        "owner_id",
        "status",
        "due_date",
    }
    clean = {k: v for k, v in updates.items() if k in allowed}

    if "asset_id" in clean and clean["asset_id"] is not None:
        asset = (
            db.query(Asset)
            .filter(
                Asset.id == clean["asset_id"],
                Asset.tenant_id == tenant_id,
                Asset.deleted_at == None,  # noqa: E711
            )
            .first()
        )
        if not asset:
            raise ValueError(f"Asset {clean['asset_id']} not found in tenant")

    # Track manual override of an auto-suggested score
    if ("likelihood" in clean or "impact" in clean) and entry.l_inputs is not None:
        entry.overridden_by = changed_by

    for key, value in clean.items():
        setattr(entry, key, value)

    # inherent_score is always L * I
    if entry.likelihood is not None and entry.impact is not None:
        entry.inherent_score = entry.likelihood * entry.impact

    # residual_score requires both residual factors
    if entry.residual_likelihood is not None and entry.residual_impact is not None:
        entry.residual_score = entry.residual_likelihood * entry.residual_impact
    else:
        entry.residual_score = None

    db.commit()
    db.refresh(entry)

    _append_history(
        db,
        entry_id=entry.id,
        tenant_id=tenant_id,
        changed_by=changed_by,
        before=before,
        after=serialize_entry(entry),
    )
    db.commit()
    db.refresh(entry)
    return entry


def _apply_fields(
    entry: RiskEntry,
    status: Optional[str],
    treatment: Optional[str],
) -> bool:
    """
    Apply only `status`/`treatment` to an entry (in memory, no commit).

    Returns True when at least one field actually changed. `status="closed"`
    leaves the rest of the entry (residual_*, scores, treatment) intact, and
    `treatment="accept"` does NOT change `status` — same side-effect semantics
    as the PATCH path (which has no status/treatment coupling either).
    """
    changed = False
    if status is not None and entry.status != status:
        entry.status = status
        changed = True
    if treatment is not None and entry.treatment != treatment:
        entry.treatment = treatment
        changed = True
    return changed


def bulk_update_status(
    db: Session,
    *,
    ids: List[uuid.UUID],
    tenant_id: uuid.UUID,
    status: Optional[str],
    treatment: Optional[str],
    changed_by: Optional[uuid.UUID],
) -> Dict[str, int]:
    """
    Bulk-apply `status` and/or `treatment` to the given entry ids.

    Semantics:
      - Tenant-scoped: ids not belonging to `tenant_id` (or not found) are
        silently skipped and never modified.
      - Entries where the requested values already match (nothing would
        change) count as skipped, not updated.
      - One RiskHistory row per MODIFIED entry, with the same {before, after}
        snapshot format as update_risk_entry. No history is written for
        skipped/unchanged entries.
      - `requested` is the number of ids submitted (duplicates included);
        duplicates are applied once. `skipped = requested - updated`, so the
        counters always add up.
    """
    requested = len(ids)
    updated = 0

    if ids:
        entries = (
            db.query(RiskEntry)
            .filter(RiskEntry.id.in_(set(ids)), RiskEntry.tenant_id == tenant_id)
            .all()
        )
    else:
        entries = []

    for entry in entries:
        before = serialize_entry(entry)
        changed = _apply_fields(entry, status, treatment)
        if not changed:
            continue

        db.commit()
        db.refresh(entry)

        _append_history(
            db,
            entry_id=entry.id,
            tenant_id=tenant_id,
            changed_by=changed_by,
            before=before,
            after=serialize_entry(entry),
        )
        db.commit()
        db.refresh(entry)
        updated += 1

    return {"requested": requested, "updated": updated, "skipped": requested - updated}


def delete_risk_entry(db: Session, entry: RiskEntry) -> None:
    db.delete(entry)
    db.commit()


# ---------------------------------------------------------------------------
# Aggregations
# ---------------------------------------------------------------------------

def _grouped_counts(db: Session, tenant_id: uuid.UUID, column) -> Dict[str, int]:
    rows = (
        db.query(column, func.count(RiskEntry.id))
        .filter(RiskEntry.tenant_id == tenant_id)
        .group_by(column)
        .all()
    )
    return {str(key): int(count) for key, count in rows if key is not None}


def summary(db: Session, tenant_id: uuid.UUID) -> Dict[str, Any]:
    total = db.query(func.count(RiskEntry.id)).filter(RiskEntry.tenant_id == tenant_id).scalar() or 0
    open_count = (
        db.query(func.count(RiskEntry.id))
        .filter(RiskEntry.tenant_id == tenant_id, RiskEntry.status == "open")
        .scalar()
        or 0
    )
    critical = (
        db.query(func.count(RiskEntry.id))
        .filter(RiskEntry.tenant_id == tenant_id, RiskEntry.inherent_score >= 15)
        .scalar()
        or 0
    )
    high = (
        db.query(func.count(RiskEntry.id))
        .filter(
            RiskEntry.tenant_id == tenant_id,
            RiskEntry.inherent_score >= 10,
            RiskEntry.inherent_score <= 14,
        )
        .scalar()
        or 0
    )
    mean_inherent = (
        db.query(func.avg(RiskEntry.inherent_score))
        .filter(RiskEntry.tenant_id == tenant_id)
        .scalar()
    )
    mean_residual = (
        db.query(func.avg(RiskEntry.residual_score))
        .filter(
            RiskEntry.tenant_id == tenant_id,
            RiskEntry.residual_score.isnot(None),
        )
        .scalar()
    )

    today = date.today()
    overdue = (
        db.query(func.count(RiskEntry.id))
        .filter(
            RiskEntry.tenant_id == tenant_id,
            *_overdue_risk_filters(today),
        )
        .scalar()
        or 0
    )
    due_30d = (
        db.query(func.count(RiskEntry.id))
        .filter(
            RiskEntry.tenant_id == tenant_id,
            RiskEntry.status != "closed",
            RiskEntry.due_date.isnot(None),
            RiskEntry.due_date >= today,
            RiskEntry.due_date <= today + timedelta(days=30),
        )
        .scalar()
        or 0
    )

    # Last 6 months (current month included), counts of entries created per month
    months: List[date] = []
    cursor = today.replace(day=1)
    for _ in range(6):
        months.append(cursor)
        cursor = (cursor - timedelta(days=1)).replace(day=1)
    months.reverse()
    month_start = months[0]

    created_rows = (
        db.query(
            func.date_trunc("month", RiskEntry.created_at).label("month"),
            func.count(RiskEntry.id),
        )
        .filter(
            RiskEntry.tenant_id == tenant_id,
            RiskEntry.created_at.isnot(None),
            RiskEntry.created_at >= month_start,
        )
        .group_by(func.date_trunc("month", RiskEntry.created_at))
        .all()
    )
    created_counts = {row[0].strftime("%Y-%m"): int(row[1]) for row in created_rows if row[0] is not None}
    by_month = [
        {"month": m.strftime("%Y-%m"), "count": created_counts.get(m.strftime("%Y-%m"), 0)}
        for m in months
    ]

    return {
        "total": int(total),
        "open": int(open_count),
        "critical": int(critical),
        "high": int(high),
        "by_status": _grouped_counts(db, tenant_id, RiskEntry.status),
        "by_treatment": _grouped_counts(db, tenant_id, RiskEntry.treatment),
        "by_category": _grouped_counts(db, tenant_id, RiskEntry.category),
        "mean_inherent": round(float(mean_inherent), 2) if mean_inherent is not None else None,
        "mean_residual": round(float(mean_residual), 2) if mean_residual is not None else None,
        "overdue": int(overdue),
        "due_30d": int(due_30d),
        "by_month": by_month,
    }


def matrix(db: Session, tenant_id: uuid.UUID) -> Dict[str, List[List[int]]]:
    inherent: List[List[int]] = [[0 for _ in range(5)] for _ in range(5)]
    residual: List[List[int]] = [[0 for _ in range(5)] for _ in range(5)]

    rows = (
        db.query(RiskEntry.likelihood, RiskEntry.impact)
        .filter(RiskEntry.tenant_id == tenant_id, RiskEntry.status != "closed")
        .all()
    )
    for l, i in rows:
        if l and i and 1 <= l <= 5 and 1 <= i <= 5:
            inherent[l - 1][i - 1] += 1

    residual_rows = (
        db.query(RiskEntry.residual_likelihood, RiskEntry.residual_impact)
        .filter(
            RiskEntry.tenant_id == tenant_id,
            RiskEntry.status != "closed",
            RiskEntry.residual_likelihood.isnot(None),
            RiskEntry.residual_impact.isnot(None),
        )
        .all()
    )
    for l, i in residual_rows:
        if l and i and 1 <= l <= 5 and 1 <= i <= 5:
            residual[l - 1][i - 1] += 1

    return {"inherent": inherent, "residual": residual}


def history_for(
    db: Session, entry: RiskEntry, limit: int = 200
) -> List[RiskHistory]:
    return (
        db.query(RiskHistory)
        .filter(RiskHistory.entry_id == entry.id, RiskHistory.tenant_id == entry.tenant_id)
        .order_by(desc(RiskHistory.created_at))
        .limit(limit)
        .all()
    )


# ---------------------------------------------------------------------------
# CSV export (RFC-4180, formula-injection safe)
# ---------------------------------------------------------------------------

_FORMULA_PREFIXES = ("=", "+", "-", "@")


def _csv_cell(value: Any) -> str:
    s = "" if value is None else str(value)
    if s and s[0] in _FORMULA_PREFIXES:
        s = "'" + s
    return s


CSV_COLUMNS = [
    "id",
    "asset_name",
    "asset_type",
    "threat_technique_id",
    "title",
    "description",
    "category",
    "likelihood",
    "impact",
    "inherent_score",
    "existing_controls",
    "residual_likelihood",
    "residual_impact",
    "residual_score",
    "treatment",
    "owner_email",
    "status",
    "due_date",
    "created_at",
]


def export_csv(db: Session, entries: List[RiskEntry]) -> str:
    enriched = {read.id: read for read in enrich_entries(db, entries)}

    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\r\n")
    writer.writerow(CSV_COLUMNS)
    for entry in entries:
        read = enriched.get(entry.id)
        writer.writerow(
            [
                _csv_cell(entry.id),
                _csv_cell(getattr(read, "asset_name", None) if read else None),
                _csv_cell(getattr(read, "asset_type_name", None) if read else None),
                _csv_cell(getattr(read, "threat_technique_id", None) if read else None),
                _csv_cell(entry.title),
                _csv_cell(entry.description),
                _csv_cell(entry.category),
                _csv_cell(entry.likelihood),
                _csv_cell(entry.impact),
                _csv_cell(entry.inherent_score),
                _csv_cell("; ".join(entry.existing_controls or [])),
                _csv_cell(entry.residual_likelihood),
                _csv_cell(entry.residual_impact),
                _csv_cell(entry.residual_score),
                _csv_cell(entry.treatment),
                _csv_cell(getattr(read, "owner_email", None) if read else None),
                _csv_cell(entry.status),
                _csv_cell(entry.due_date.isoformat() if entry.due_date else None),
                _csv_cell(entry.created_at.isoformat() if entry.created_at else None),
            ]
        )
    return output.getvalue()
