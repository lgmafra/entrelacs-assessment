from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domain.summary import AverageStatus


class LoginIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=200)


class UserOut(BaseModel):
    id: UUID
    name: str
    email: str
    role: str
    organization_name: str
    team_name: str | None


class DraftUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    connection: int | None = None
    support: int | None = None
    workload: int | None = None

    @field_validator("connection", "support", "workload")
    @classmethod
    def within_scale(cls, value: int | None) -> int | None:
        if value is not None and not 0 <= value <= 10:
            raise ValueError("must be between 0 and 10")
        return value


class CheckInOut(BaseModel):
    id: UUID
    status: str
    connection: int | None
    support: int | None
    workload: int | None
    score: str | None
    submitted_at: datetime | None
    updated_at: datetime


class TeamOut(BaseModel):
    id: UUID
    name: str


class SummaryOut(BaseModel):
    reporting_month: str
    reporting_month_label: str
    organization_name: str
    team_name: str | None
    teams: list[TeamOut]
    eligible_count: int
    respondent_count: int
    participation_percent: str | None
    average_score: str | None
    average_status: AverageStatus
