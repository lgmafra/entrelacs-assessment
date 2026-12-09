from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session

from app.domain.period import reporting_month_key, reporting_month_label, reporting_window
from app.domain.scoring import format_tenth
from app.domain.summary import summarize
from app.errors import ServiceError
from app.models import CheckIn, CheckInStatus, Team, User, UserRole
from app.schemas import SummaryOut, TeamOut


def report_summary(session: Session, user: User, team_id: UUID | None) -> SummaryOut:
    if user.role != UserRole.hr:
        raise ServiceError(403, "You do not have access to this resource.")

    teams = list(
        session.scalars(
            select(Team).where(Team.organization_id == user.organization_id).order_by(Team.name)
        )
    )
    team_name = None
    if team_id is not None:
        team = next((item for item in teams if item.id == team_id), None)
        if team is None:
            # Another organization's team id is not distinguishable from a missing one.
            raise ServiceError(404, "Team not found.")
        team_name = team.name

    eligible = _eligible_employees(user, team_id)
    eligible_count = session.scalar(select(func.count()).select_from(User).where(*eligible)) or 0

    start, end = reporting_window()
    # DISTINCT ON keeps each employee's latest submitted check-in in the month.
    # The employee id is used only to collapse rows and is not returned.
    latest = (
        select(CheckIn.employee_id, CheckIn.score)
        .where(
            CheckIn.status == CheckInStatus.submitted,
            CheckIn.submitted_at >= start,
            CheckIn.submitted_at < end,
            CheckIn.employee_id.in_(select(User.id).where(*_eligible_employees(user, team_id))),
        )
        .ext(distinct_on(CheckIn.employee_id))
        .order_by(CheckIn.employee_id, CheckIn.submitted_at.desc(), CheckIn.id.desc())
    ).subquery()
    scores = [Decimal(row.score) for row in session.execute(select(latest.c.score))]
    summary = summarize(eligible_count=eligible_count, scores=scores)

    return SummaryOut(
        reporting_month=reporting_month_key(),
        reporting_month_label=reporting_month_label(),
        organization_name=user.organization.name,
        team_name=team_name,
        teams=[TeamOut(id=item.id, name=item.name) for item in teams],
        eligible_count=summary.eligible_count,
        respondent_count=summary.respondent_count,
        participation_percent=_format(summary.participation_percent),
        average_score=_format(summary.average_score),
        average_status=summary.average_status,
    )


def _eligible_employees(user: User, team_id: UUID | None) -> list:
    conditions = [
        User.organization_id == user.organization_id,
        User.role == UserRole.employee,
    ]
    if team_id is not None:
        conditions.append(User.team_id == team_id)
    return conditions


def _format(value: Decimal | None) -> str | None:
    if value is None:
        return None
    return format_tenth(value)
