from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_hr
from app.models import User
from app.schemas import SummaryOut
from app.services.reporting import report_summary

router = APIRouter(prefix="/hr", tags=["hr"])


@router.get("/summary", response_model=SummaryOut)
def summary(
    team_id: UUID | None = None,
    user: User = Depends(require_hr),
    session: Session = Depends(get_db),
) -> SummaryOut:
    return report_summary(session, user, team_id)
