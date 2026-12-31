"""Add automation_rules and automation_executions tables.

Revision ID: 0002_automation_tables
Revises: 0001_initial_schema
Create Date: 2026-12-31
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_automation_tables"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    bind = op.get_bind()
    existing_tables = set(sa.inspect(bind).get_table_names())

    if "automation_rules" not in existing_tables:
        op.create_table(
            "automation_rules",
            sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
            sa.Column(
                "organization_id",
                sa.String(length=36),
                sa.ForeignKey("organizations.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "created_by_id",
                sa.String(length=36),
                sa.ForeignKey("users.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("name", sa.String(length=160), nullable=False),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("trigger_type", sa.String(length=64), nullable=False),
            sa.Column("conditions", sa.JSON(), nullable=False),
            sa.Column("action_type", sa.String(length=64), nullable=False),
            sa.Column("action_config", sa.JSON(), nullable=False),
            sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_automation_rules_organization_id", "automation_rules", ["organization_id"])
        op.create_index("ix_automation_rules_trigger_type", "automation_rules", ["trigger_type"])
        op.create_index(
            "ix_automation_rules_org_enabled",
            "automation_rules",
            ["organization_id", "is_enabled"],
        )

    if "automation_executions" not in existing_tables:
        op.create_table(
            "automation_executions",
            sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
            sa.Column(
                "organization_id",
                sa.String(length=36),
                sa.ForeignKey("organizations.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column(
                "rule_id",
                sa.String(length=36),
                sa.ForeignKey("automation_rules.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("trigger_type", sa.String(length=64), nullable=False),
            sa.Column("idempotency_key", sa.String(length=160), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False, server_default="completed"),
            sa.Column("attempt_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("rule_id", "idempotency_key", name="uq_automation_rule_idempotency"),
        )
        op.create_index("ix_automation_executions_organization_id", "automation_executions", ["organization_id"])
        op.create_index("ix_automation_executions_rule_id", "automation_executions", ["rule_id"])
        op.create_index(
            "ix_automation_executions_org_created",
            "automation_executions",
            ["organization_id", "created_at"],
        )


def downgrade() -> None:
    bind = op.get_bind()
    existing_tables = set(sa.inspect(bind).get_table_names())

    if "automation_executions" in existing_tables:
        op.drop_index("ix_automation_executions_org_created", table_name="automation_executions")
        op.drop_index("ix_automation_executions_rule_id", table_name="automation_executions")
        op.drop_index("ix_automation_executions_organization_id", table_name="automation_executions")
        op.drop_table("automation_executions")

    if "automation_rules" in existing_tables:
        op.drop_index("ix_automation_rules_org_enabled", table_name="automation_rules")
        op.drop_index("ix_automation_rules_trigger_type", table_name="automation_rules")
        op.drop_index("ix_automation_rules_organization_id", table_name="automation_rules")
        op.drop_table("automation_rules")
