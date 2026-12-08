"""Seed the named workspace used by the local Compose demo."""
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.models import Area, Asset, AssetStatus, AssetType, Role, Site, Tenant, User
from app.models.risk_register import RiskEntry, RiskHistory
from app.crud.risk_register import serialize_entry
from app.services.auth import get_password_hash
from app.setup_system import TENANT_SLUG

WORKSPACE_NAME = "Northstar Process Works"
REVIEWER_EMAIL = "reviewer@northstar.example"

EQUIPMENT_RISKS = {
    "EQ-P101": ("Loss of boiler feedwater", "Verify low-flow alarms and the installed standby pump.", 3, 5),
    "EQ-C201": ("Packaging conveyor outage", "Review motor protection and document the reset procedure.", 2, 3),
    "EQ-AC301": ("Loss of instrument air", "Confirm reserve capacity and complete the planned compressor inspection.", 3, 4),
    "EQ-V401": ("Insufficient cooling after drive failure", "Check the high-temperature alarm and document the drive replacement plan.", 2, 4),
}

EQUIPMENT = (
    ("EQ-P101", "Boiler feed pump P-101", "Pump", "pi-refresh", "high", "Active",
     "Feeds treated water into the boiler. The boiler feed controller supervises operation."),
    ("EQ-C201", "Packaging conveyor C-201", "Conveyor", "pi-arrows-h", "medium", "Active",
     "Moves sealed products from the packaging cell to inspection."),
    ("EQ-AC301", "Plant air compressor AC-301", "Compressor", "pi-sliders-h", "high", "In maintenance",
     "Supplies instrument air to production. This demo record is awaiting a maintenance check."),
    ("EQ-V401", "Cooling tower drive V-401", "Variable frequency drive", "pi-bolt", "high", "Active",
     "Regulates the cooling tower fan motor to maintain the process water temperature."),
)


def seed_workspace_demo(db: Session, reviewer_password: str) -> None:
    tenant = db.query(Tenant).filter_by(slug=TENANT_SLUG).with_for_update().one_or_none()
    if tenant is None:
        return
    if tenant.name == "Default Tenant":
        tenant.name = WORKSPACE_NAME

    reviewer = db.query(User).filter_by(email=REVIEWER_EMAIL, tenant_id=tenant.id).first()
    if reviewer is None:
        editor_role = db.query(Role).filter_by(tenant_id=tenant.id, name="editor").one()
        reviewer = User(
            tenant_id=tenant.id,
            email=REVIEWER_EMAIL,
            name="Northstar Reviewer",
            password_hash=get_password_hash(reviewer_password),
            role_id=editor_role.id,
        )
        db.add(reviewer)
        db.flush()

    site = db.query(Site).filter_by(tenant_id=tenant.id, name="Main Production Plant").first()
    if site:
        area = db.query(Area).filter_by(tenant_id=tenant.id, site_id=site.id, name="Assembly Line A").first()
        statuses = {item.name: item.id for item in db.query(AssetStatus).filter_by(tenant_id=tenant.id)}
        types = {item.name: item for item in db.query(AssetType).filter_by(tenant_id=tenant.id)}
        existing_tags = {
            tag for (tag,) in db.query(Asset.tag).filter(
                Asset.tenant_id == tenant.id, Asset.tag.in_([record[0] for record in EQUIPMENT])
            )
        }
        for tag, name, kind, icon, criticality, status, description in EQUIPMENT:
            if tag in existing_tags:
                continue
            if kind not in types:
                types[kind] = AssetType(tenant_id=tenant.id, name=kind, icon=icon, purdue_level=0)
                db.add(types[kind])
                db.flush()
            asset = Asset(
                tenant_id=tenant.id,
                name=name,
                tag=tag,
                site_id=site.id,
                area_id=area.id if area else None,
                asset_type_id=types[kind].id,
                status_id=statuses[status],
                description=description,
                business_criticality=criticality,
                purdue_level=0,
            )
            db.add(asset)
            db.flush()

            title, follow_up, likelihood, impact = EQUIPMENT_RISKS[tag]
            risk = RiskEntry(
                tenant_id=tenant.id,
                asset_id=asset.id,
                title=title,
                description=follow_up,
                category="hw_failure",
                likelihood=likelihood,
                impact=impact,
                inherent_score=likelihood * impact,
                treatment="mitigate",
                status="open",
                owner_id=reviewer.id,
                created_by=reviewer.id,
                due_date=date.today() + timedelta(days=30),
            )
            db.add(risk)
            db.flush()
            db.add(RiskHistory(
                tenant_id=tenant.id,
                entry_id=risk.id,
                changed_by=reviewer.id,
                snapshot={"before": None, "after": serialize_entry(risk)},
            ))
    db.commit()
