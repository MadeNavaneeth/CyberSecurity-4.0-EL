# backend/app/models/risk_register.py
import uuid
from sqlalchemy import (
    Column,
    String,
    DateTime,
    Date,
    Text,
    ForeignKey,
    Integer,
    SmallInteger,
    CheckConstraint,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base

RISK_CATEGORIES = (
    "unauth_access",
    "malware",
    "firmware",
    "network",
    "insider",
    "supply_chain",
    "hw_failure",
    "other",
)

RISK_TREATMENTS = ("mitigate", "accept", "transfer", "avoid")

RISK_STATUSES = ("open", "in_progress", "mitigated", "accepted", "closed")


class ThreatLibrary(Base):
    """
    Threat Library: global (tenant-independent) catalog of known threat
    techniques, primarily based on MITRE ATT&CK for ICS.

    Seeded by app.init_data.seed_risk_register. Not tenant-scoped.
    """

    __tablename__ = "threat_library"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    technique_id = Column(String(20), nullable=False, unique=True, index=True)
    tactic = Column(String(100), nullable=True)
    category = Column(String(50), nullable=False, default="other")
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=func.now())

    __table_args__ = (
        CheckConstraint(
            "category IN ('unauth_access', 'malware', 'firmware', 'network', 'insider', 'supply_chain', 'hw_failure', 'other')",
            name="ck_threat_library_category",
        ),
    )


class RiskEntry(Base):
    """
    Risk Entry: a threat-specific risk register row for an industrial asset.

    Likelihood/Impact are scored on a 1-5 scale; inherent_score = L * I (1-25)
    and is stored (not computed on the fly) to keep sorting/filtering cheap.
    residual_* holds the post-treatment evaluation (nullable until assessed).
    l_inputs / i_inputs store the exact factor dictionaries produced by the
    auto-suggestion rules (app.services.risk_register_rules) or, when the
    values were entered manually, nothing (NULL).
    """

    __tablename__ = "risk_entries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True)
    asset_id = Column(
        UUID(as_uuid=True),
        ForeignKey("assets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    threat_id = Column(
        UUID(as_uuid=True),
        ForeignKey("threat_library.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(50), nullable=False, default="other")

    likelihood = Column(SmallInteger, nullable=False)
    impact = Column(SmallInteger, nullable=False)
    inherent_score = Column(Integer, nullable=False, index=True)

    existing_controls = Column(JSONB, nullable=False, default=list)

    residual_likelihood = Column(SmallInteger, nullable=True)
    residual_impact = Column(SmallInteger, nullable=True)
    residual_score = Column(Integer, nullable=True)

    treatment = Column(String(20), nullable=False, default="mitigate")
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(20), nullable=False, default="open", index=True)
    due_date = Column(Date, nullable=True)

    l_inputs = Column(JSONB, nullable=True)
    i_inputs = Column(JSONB, nullable=True)
    overridden_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    asset = relationship("Asset", foreign_keys=[asset_id])
    threat = relationship("ThreatLibrary", foreign_keys=[threat_id])
    owner = relationship("User", foreign_keys=[owner_id])
    history = relationship(
        "RiskHistory",
        back_populates="entry",
        cascade="all, delete-orphan",
        order_by="desc(RiskHistory.created_at)",
    )

    __table_args__ = (
        CheckConstraint("likelihood BETWEEN 1 AND 5", name="ck_risk_entry_likelihood"),
        CheckConstraint("impact BETWEEN 1 AND 5", name="ck_risk_entry_impact"),
        CheckConstraint("residual_likelihood IS NULL OR residual_likelihood BETWEEN 1 AND 5", name="ck_risk_entry_residual_likelihood"),
        CheckConstraint("residual_impact IS NULL OR residual_impact BETWEEN 1 AND 5", name="ck_risk_entry_residual_impact"),
        CheckConstraint("inherent_score BETWEEN 1 AND 25", name="ck_risk_entry_inherent_score"),
        CheckConstraint(
            "category IN ('unauth_access', 'malware', 'firmware', 'network', 'insider', 'supply_chain', 'hw_failure', 'other')",
            name="ck_risk_entry_category",
        ),
        CheckConstraint(
            "treatment IN ('mitigate', 'accept', 'transfer', 'avoid')",
            name="ck_risk_entry_treatment",
        ),
        CheckConstraint(
            "status IN ('open', 'in_progress', 'mitigated', 'accepted', 'closed')",
            name="ck_risk_entry_status",
        ),
    )


class RiskHistory(Base):
    """
    Risk History: immutable snapshot log of RiskEntry changes.

    snapshot = {"before": {...}|None, "after": {...}|None} serialized as JSON.
    """

    __tablename__ = "risk_history"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    entry_id = Column(
        UUID(as_uuid=True),
        ForeignKey("risk_entries.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True)
    changed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    snapshot = Column(JSONB, nullable=False, default=dict)
    created_at = Column(DateTime, default=func.now())

    entry = relationship("RiskEntry", back_populates="history")
