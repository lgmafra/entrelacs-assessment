"""Create organizations, teams, users, and check-ins.

Revision ID: 0001_initial
Revises:
Create Date: 2026-11-01

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

user_role = postgresql.ENUM("employee", "hr", name="user_role", create_type=False)
check_in_status = postgresql.ENUM("draft", "submitted", name="check_in_status", create_type=False)


def upgrade() -> None:
    postgresql.ENUM("employee", "hr", name="user_role").create(op.get_bind(), checkfirst=True)
    postgresql.ENUM("draft", "submitted", name="check_in_status").create(op.get_bind(), checkfirst=True)

    op.create_table(
        "organizations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "teams",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "name", name="uq_teams_org_name"),
    )
    op.create_index("ix_teams_organization_id", "teams", ["organization_id"])
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("team_id", sa.Uuid(), nullable=True),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", user_role, nullable=False),
        sa.CheckConstraint(
            "(role = 'employee' AND team_id IS NOT NULL) OR (role = 'hr' AND team_id IS NULL)",
            name="ck_users_team_matches_role",
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["team_id"], ["teams.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_organization_id", "users", ["organization_id"])
    op.create_table(
        "check_ins",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("status", check_in_status, nullable=False),
        sa.Column("connection", sa.SmallInteger(), nullable=True),
        sa.Column("support", sa.SmallInteger(), nullable=True),
        sa.Column("workload", sa.SmallInteger(), nullable=True),
        sa.Column("score", sa.Numeric(precision=4, scale=1), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "connection IS NULL OR connection BETWEEN 0 AND 10",
            name="ck_check_ins_connection_range",
        ),
        sa.CheckConstraint(
            "support IS NULL OR support BETWEEN 0 AND 10",
            name="ck_check_ins_support_range",
        ),
        sa.CheckConstraint(
            "workload IS NULL OR workload BETWEEN 0 AND 10",
            name="ck_check_ins_workload_range",
        ),
        sa.CheckConstraint(
            "("
            "status = 'draft' AND score IS NULL AND submitted_at IS NULL"
            ") OR ("
            "status = 'submitted' AND score IS NOT NULL AND submitted_at IS NOT NULL "
            "AND connection IS NOT NULL AND support IS NOT NULL AND workload IS NOT NULL"
            ")",
            name="ck_check_ins_status_shape",
        ),
        sa.ForeignKeyConstraint(["employee_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_check_ins_employee_submitted",
        "check_ins",
        ["employee_id", "submitted_at"],
    )
    op.create_index(
        "uq_one_draft_per_employee",
        "check_ins",
        ["employee_id"],
        unique=True,
        postgresql_where=sa.text("status = 'draft'"),
    )


def downgrade() -> None:
    op.drop_index("uq_one_draft_per_employee", table_name="check_ins")
    op.drop_index("ix_check_ins_employee_submitted", table_name="check_ins")
    op.drop_table("check_ins")
    op.drop_index("ix_users_organization_id", table_name="users")
    op.drop_table("users")
    op.drop_index("ix_teams_organization_id", table_name="teams")
    op.drop_table("teams")
    op.drop_table("organizations")
    postgresql.ENUM(name="check_in_status").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="user_role").drop(op.get_bind(), checkfirst=True)
