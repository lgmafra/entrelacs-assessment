from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.sql import Select

from app.domain.scoring import score_answers
from app.errors import ServiceError
from app.models import CheckIn, CheckInStatus, User, UserRole

ANSWER_FIELDS = ("connection", "support", "workload")


def list_checkins(session: Session, user: User) -> list[CheckIn]:
    _ensure_employee(user)
    return list(
        session.scalars(
            select(CheckIn)
            .where(CheckIn.employee_id == user.id)
            .order_by(CheckIn.submitted_at.desc().nulls_first(), CheckIn.created_at.desc())
        )
    )


def get_checkin(session: Session, user: User, checkin_id: UUID) -> CheckIn:
    _ensure_employee(user)
    checkin = session.scalar(_owned_checkin(user, checkin_id))
    if checkin is None:
        raise ServiceError(404, "Check-in not found.")
    return checkin


def create_draft(session: Session, user: User) -> CheckIn:
    _ensure_employee(user)
    existing = session.scalar(
        select(CheckIn.id).where(
            CheckIn.employee_id == user.id,
            CheckIn.status == CheckInStatus.draft,
        )
    )
    if existing is not None:
        raise ServiceError(409, "You already have a check-in in progress.")

    checkin = CheckIn(employee_id=user.id, status=CheckInStatus.draft)
    session.add(checkin)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise ServiceError(409, "You already have a check-in in progress.") from None
    session.refresh(checkin)
    return checkin


def update_draft(
    session: Session,
    user: User,
    checkin_id: UUID,
    changes: dict[str, int | None],
) -> CheckIn:
    checkin = _locked_draft_or_owned(session, user, checkin_id)
    if checkin.status != CheckInStatus.draft:
        raise ServiceError(409, "Submitted check-ins cannot be edited.")
    _apply_answers(checkin, changes)
    session.commit()
    session.refresh(checkin)
    return checkin


def submit_checkin(
    session: Session,
    user: User,
    checkin_id: UUID,
    changes: dict[str, int | None] | None,
) -> CheckIn:
    checkin = _locked_draft_or_owned(session, user, checkin_id)
    if checkin.status != CheckInStatus.draft:
        raise ServiceError(409, "Submitted check-ins cannot be edited.")
    if changes:
        _apply_answers(checkin, changes)
    if checkin.connection is None or checkin.support is None or checkin.workload is None:
        # Keep whatever was valid so a rejected submit does not discard progress.
        checkin.updated_at = datetime.now(UTC)
        session.commit()
        raise ServiceError(422, "Answer all three questions before submitting.")

    now = datetime.now(UTC)
    checkin.score = score_answers(checkin.connection, checkin.support, checkin.workload)
    checkin.status = CheckInStatus.submitted
    checkin.submitted_at = now
    checkin.updated_at = now
    session.commit()
    session.refresh(checkin)
    return checkin


def _ensure_employee(user: User) -> None:
    if user.role != UserRole.employee:
        raise ServiceError(403, "You do not have access to this resource.")


def _owned_checkin(user: User, checkin_id: UUID) -> Select[tuple[CheckIn]]:
    # Ownership is part of the lookup, so another employee's id looks missing.
    return select(CheckIn).where(CheckIn.id == checkin_id, CheckIn.employee_id == user.id)


def _locked_draft_or_owned(session: Session, user: User, checkin_id: UUID) -> CheckIn:
    _ensure_employee(user)
    checkin = session.scalar(_owned_checkin(user, checkin_id).with_for_update())
    if checkin is None:
        raise ServiceError(404, "Check-in not found.")
    return checkin


def _apply_answers(checkin: CheckIn, changes: dict[str, int | None]) -> None:
    for field in ANSWER_FIELDS:
        if field in changes:
            setattr(checkin, field, changes[field])
    checkin.updated_at = datetime.now(UTC)
