from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_employee
from app.models import CheckIn, User
from app.schemas import CheckInOut, DraftUpdate
from app.services.checkins import (
    create_draft,
    get_checkin,
    list_checkins,
    submit_checkin,
    update_draft,
)

router = APIRouter(prefix="/check-ins", tags=["check-ins"])


def to_checkin_out(checkin: CheckIn) -> CheckInOut:
    return CheckInOut(
        id=checkin.id,
        status=checkin.status.value,
        connection=checkin.connection,
        support=checkin.support,
        workload=checkin.workload,
        score=None if checkin.score is None else f"{checkin.score:.1f}",
        submitted_at=checkin.submitted_at,
        updated_at=checkin.updated_at,
    )


@router.get("", response_model=list[CheckInOut])
def list_mine(
    user: User = Depends(require_employee),
    session: Session = Depends(get_db),
) -> list[CheckInOut]:
    return [to_checkin_out(checkin) for checkin in list_checkins(session, user)]


@router.post("", response_model=CheckInOut, status_code=201)
def create(
    user: User = Depends(require_employee),
    session: Session = Depends(get_db),
) -> CheckInOut:
    return to_checkin_out(create_draft(session, user))


@router.get("/{checkin_id}", response_model=CheckInOut)
def get_one(
    checkin_id: UUID,
    user: User = Depends(require_employee),
    session: Session = Depends(get_db),
) -> CheckInOut:
    return to_checkin_out(get_checkin(session, user, checkin_id))


@router.patch("/{checkin_id}", response_model=CheckInOut)
def update(
    checkin_id: UUID,
    payload: DraftUpdate,
    user: User = Depends(require_employee),
    session: Session = Depends(get_db),
) -> CheckInOut:
    changes = payload.model_dump(exclude_unset=True)
    return to_checkin_out(update_draft(session, user, checkin_id, changes))


@router.post("/{checkin_id}/submit", response_model=CheckInOut)
def submit(
    checkin_id: UUID,
    payload: DraftUpdate | None = None,
    user: User = Depends(require_employee),
    session: Session = Depends(get_db),
) -> CheckInOut:
    changes = None if payload is None else payload.model_dump(exclude_unset=True)
    return to_checkin_out(submit_checkin(session, user, checkin_id, changes))
