import enum
import uuid
from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    SmallInteger,
    String,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

UTC = ZoneInfo("UTC")


def utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class UserRole(str, enum.Enum):
    employee = "employee"
    hr = "hr"


class CheckInStatus(str, enum.Enum):
    draft = "draft"
    submitted = "submitted"


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)

    teams: Mapped[list["Team"]] = relationship(back_populates="organization")
    users: Mapped[list["User"]] = relationship(back_populates="organization")


class Team(Base):
    __tablename__ = "teams"
    __table_args__ = (
        UniqueConstraint("organization_id", "name", name="uq_teams_org_name"),
        Index("ix_teams_organization_id", "organization_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)

    organization: Mapped[Organization] = relationship(back_populates="teams")
    members: Mapped[list["User"]] = relationship(back_populates="team")


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "(role = 'employee' AND team_id IS NOT NULL) OR (role = 'hr' AND team_id IS NULL)",
            name="ck_users_team_matches_role",
        ),
        Index("ix_users_organization_id", "organization_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=False
    )
    team_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("teams.id", ondelete="RESTRICT"), nullable=True
    )
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole, name="user_role"), nullable=False)

    organization: Mapped[Organization] = relationship(back_populates="users")
    team: Mapped[Team | None] = relationship(back_populates="members")
    check_ins: Mapped[list["CheckIn"]] = relationship(back_populates="employee")


class CheckIn(Base):
    __tablename__ = "check_ins"
    __table_args__ = (
        CheckConstraint(
            "connection IS NULL OR connection BETWEEN 0 AND 10",
            name="ck_check_ins_connection_range",
        ),
        CheckConstraint(
            "support IS NULL OR support BETWEEN 0 AND 10",
            name="ck_check_ins_support_range",
        ),
        CheckConstraint(
            "workload IS NULL OR workload BETWEEN 0 AND 10",
            name="ck_check_ins_workload_range",
        ),
        CheckConstraint(
            "("
            "status = 'draft' AND score IS NULL AND submitted_at IS NULL"
            ") OR ("
            "status = 'submitted' AND score IS NOT NULL AND submitted_at IS NOT NULL "
            "AND connection IS NOT NULL AND support IS NOT NULL AND workload IS NOT NULL"
            ")",
            name="ck_check_ins_status_shape",
        ),
        Index("ix_check_ins_employee_submitted", "employee_id", "submitted_at"),
        # A person can keep earlier submissions, but only one unfinished draft.
        Index(
            "uq_one_draft_per_employee",
            "employee_id",
            unique=True,
            postgresql_where=text("status = 'draft'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    employee_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[CheckInStatus] = mapped_column(
        Enum(CheckInStatus, name="check_in_status"), nullable=False
    )
    connection: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    support: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    workload: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    score: Mapped[Decimal | None] = mapped_column(Numeric(4, 1), nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        server_default=func.now(),
        onupdate=utcnow,
        nullable=False,
    )

    employee: Mapped[User] = relationship(back_populates="check_ins")
