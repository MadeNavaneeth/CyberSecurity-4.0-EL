"""create_risk_register_models

Revision ID: create_risk_register_models
Revises: print_tpl_tenant_key
Create Date: 2026-11-12 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'create_risk_register_models'
down_revision: Union[str, None] = 'print_tpl_tenant_key'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create the risk register module tables (threat_library, risk_entries, risk_history)."""
    op.create_table(
        'threat_library',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('technique_id', sa.String(20), nullable=False),
        sa.Column('tactic', sa.String(100), nullable=True),
        sa.Column('category', sa.String(50), nullable=False, server_default='other'),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.UniqueConstraint('technique_id', name='uq_threat_library_technique_id'),
        sa.CheckConstraint(
            "category IN ('unauth_access', 'malware', 'firmware', 'network', 'insider', 'supply_chain', 'hw_failure', 'other')",
            name='ck_threat_library_category',
        ),
    )
    op.create_index('idx_threat_library_category', 'threat_library', ['category'])

    op.create_table(
        'risk_entries',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('tenants.id'), nullable=False),
        sa.Column('asset_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('assets.id', ondelete='CASCADE'), nullable=False),
        sa.Column('threat_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('threat_library.id', ondelete='SET NULL'), nullable=True),
        sa.Column('title', sa.String(255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('category', sa.String(50), nullable=False, server_default='other'),
        sa.Column('likelihood', sa.SmallInteger(), nullable=False),
        sa.Column('impact', sa.SmallInteger(), nullable=False),
        sa.Column('inherent_score', sa.Integer(), nullable=False),
        sa.Column('existing_controls', postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column('residual_likelihood', sa.SmallInteger(), nullable=True),
        sa.Column('residual_impact', sa.SmallInteger(), nullable=True),
        sa.Column('residual_score', sa.Integer(), nullable=True),
        sa.Column('treatment', sa.String(20), nullable=False, server_default='mitigate'),
        sa.Column('owner_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, server_default='open'),
        sa.Column('due_date', sa.Date(), nullable=True),
        sa.Column('l_inputs', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('i_inputs', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('overridden_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.CheckConstraint('likelihood BETWEEN 1 AND 5', name='ck_risk_entry_likelihood'),
        sa.CheckConstraint('impact BETWEEN 1 AND 5', name='ck_risk_entry_impact'),
        sa.CheckConstraint('residual_likelihood IS NULL OR residual_likelihood BETWEEN 1 AND 5', name='ck_risk_entry_residual_likelihood'),
        sa.CheckConstraint('residual_impact IS NULL OR residual_impact BETWEEN 1 AND 5', name='ck_risk_entry_residual_impact'),
        sa.CheckConstraint('inherent_score BETWEEN 1 AND 25', name='ck_risk_entry_inherent_score'),
        sa.CheckConstraint(
            "category IN ('unauth_access', 'malware', 'firmware', 'network', 'insider', 'supply_chain', 'hw_failure', 'other')",
            name='ck_risk_entry_category',
        ),
        sa.CheckConstraint(
            "treatment IN ('mitigate', 'accept', 'transfer', 'avoid')",
            name='ck_risk_entry_treatment',
        ),
        sa.CheckConstraint(
            "status IN ('open', 'in_progress', 'mitigated', 'accepted', 'closed')",
            name='ck_risk_entry_status',
        ),
    )
    op.create_index('idx_risk_entries_tenant_id', 'risk_entries', ['tenant_id'])
    op.create_index('idx_risk_entries_asset_id', 'risk_entries', ['asset_id'])
    op.create_index('idx_risk_entries_status', 'risk_entries', ['status'])
    op.create_index('idx_risk_entries_inherent_score', 'risk_entries', ['inherent_score'])
    op.create_index('idx_risk_entries_threat_id', 'risk_entries', ['threat_id'])
    op.create_index('idx_risk_entries_owner_id', 'risk_entries', ['owner_id'])
    op.create_index('idx_risk_entries_due_date', 'risk_entries', ['due_date'])

    op.create_table(
        'risk_history',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('entry_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('risk_entries.id', ondelete='CASCADE'), nullable=False),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('tenants.id'), nullable=False),
        sa.Column('changed_by', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('snapshot', postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now()),
    )
    op.create_index('idx_risk_history_entry_id', 'risk_history', ['entry_id'])
    op.create_index('idx_risk_history_tenant_id', 'risk_history', ['tenant_id'])
    op.create_index('idx_risk_history_created_at', 'risk_history', ['created_at'])


def downgrade() -> None:
    """Drop the risk register tables."""
    op.drop_table('risk_history')
    op.drop_table('risk_entries')
    op.drop_table('threat_library')
