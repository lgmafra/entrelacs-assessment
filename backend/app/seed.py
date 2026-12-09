"""Synthetic organizations for the local demo.

Every seeded account uses the same password, ``wellbeing-demo``. These are
local demonstration credentials, not secrets for a real service.

November 2026 is the reporting month. The dataset includes a team with at
least five respondents, teams with one to four, a team with none, and a team
with no employees. Drafts, older submissions, and check-ins outside the month
are present so the aggregation rules can be checked.
"""

from datetime import datetime
from typing import NamedTuple

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.domain.scoring import score_answers
from app.models import CheckIn, CheckInStatus, Organization, Team, User, UserRole
from app.security import hash_password

DEMO_PASSWORD = "wellbeing-demo"

Answers = tuple[int | None, int | None, int | None]
Event = tuple[str, Answers]


class EmployeeSeed(NamedTuple):
    name: str
    email: str
    events: tuple[Event, ...]


class TeamSeed(NamedTuple):
    name: str
    employees: tuple[EmployeeSeed, ...]


class OrganizationSeed(NamedTuple):
    name: str
    hr_name: str
    hr_email: str
    teams: tuple[TeamSeed, ...]


ORGANIZATIONS: tuple[OrganizationSeed, ...] = (
    OrganizationSeed(
        name="Northwind Labs",
        hr_name="Alex Morgan",
        hr_email="alex.morgan@northwind.example",
        teams=(
            TeamSeed(
                name="Design",
                employees=(
                    EmployeeSeed(
                        "Jamie Lee",
                        "jamie.lee@northwind.example",
                        (
                            ("2026-10-15T15:00:00+00:00", (2, 2, 2)),
                            ("2026-11-03T15:00:00+00:00", (4, 4, 4)),
                            ("2026-11-18T15:00:00+00:00", (8, 7, 9)),
                            ("draft", (1, None, 3)),
                        ),
                    ),
                    EmployeeSeed(
                        "Nora Alvarez",
                        "nora.alvarez@northwind.example",
                        (("2026-11-05T15:00:00+00:00", (6, 6, 6)),),
                    ),
                    EmployeeSeed(
                        "Chris Okonkwo",
                        "chris.okonkwo@northwind.example",
                        (("2026-11-06T15:00:00+00:00", (7, 7, 7)),),
                    ),
                    EmployeeSeed(
                        "Elena Vasquez",
                        "elena.vasquez@northwind.example",
                        (("2026-11-08T15:00:00+00:00", (9, 9, 9)),),
                    ),
                    EmployeeSeed(
                        "Ben Ito",
                        "ben.ito@northwind.example",
                        (("2026-11-09T15:00:00+00:00", (5, 5, 8)),),
                    ),
                    EmployeeSeed(
                        "Hannah Brooks",
                        "hannah.brooks@northwind.example",
                        (("2026-11-11T15:00:00+00:00", (10, 10, 10)),),
                    ),
                ),
            ),
            TeamSeed(
                name="Support",
                employees=(
                    EmployeeSeed(
                        "Priya Shah",
                        "priya.shah@northwind.example",
                        (("2026-11-04T15:00:00+00:00", (5, 5, 5)),),
                    ),
                    EmployeeSeed(
                        "Owen Clarke",
                        "owen.clarke@northwind.example",
                        (("2026-11-07T15:00:00+00:00", (8, 8, 8)),),
                    ),
                    EmployeeSeed(
                        "Maya Rossi",
                        "maya.rossi@northwind.example",
                        (("2026-11-12T15:00:00+00:00", (2, 2, 2)),),
                    ),
                    EmployeeSeed(
                        "Lina Berg",
                        "lina.berg@northwind.example",
                        (("draft", (9, 9, None)),),
                    ),
                ),
            ),
            TeamSeed(
                name="Research",
                employees=(
                    EmployeeSeed(
                        "Theo Martin",
                        "theo.martin@northwind.example",
                        (
                            ("2026-10-20T15:00:00+00:00", (9, 9, 9)),
                            ("draft", (4, 4, 4)),
                        ),
                    ),
                    EmployeeSeed(
                        "Amira Hassan",
                        "amira.hassan@northwind.example",
                        (("draft", (3, None, None)),),
                    ),
                    EmployeeSeed("Jonah Wright", "jonah.wright@northwind.example", ()),
                ),
            ),
            TeamSeed(name="Archive", employees=()),
        ),
    ),
    OrganizationSeed(
        name="Harbor & Co",
        hr_name="Riley Chen",
        hr_email="riley.chen@harbor.example",
        teams=(
            TeamSeed(
                name="Operations",
                employees=(
                    EmployeeSeed(
                        "Sam Patel",
                        "sam.patel@harbor.example",
                        (
                            ("2026-11-01T15:00:00+00:00", (10, 10, 10)),
                            ("2026-11-20T15:00:00+00:00", (7, 8, 9)),
                        ),
                    ),
                    EmployeeSeed(
                        "Quinn Adler",
                        "quinn.adler@harbor.example",
                        (
                            ("2026-11-02T15:00:00+00:00", (7, 8, 6)),
                            ("draft", (1, 1, 1)),
                        ),
                    ),
                    EmployeeSeed(
                        "Rosa Nguyen",
                        "rosa.nguyen@harbor.example",
                        (("2026-11-10T15:00:00+00:00", (4, 5, 6)),),
                    ),
                    EmployeeSeed(
                        "Felix Meyer",
                        "felix.meyer@harbor.example",
                        (("2026-11-14T15:00:00+00:00", (9, 8, 7)),),
                    ),
                    EmployeeSeed(
                        "Imani Diallo",
                        "imani.diallo@harbor.example",
                        (("2026-11-16T15:00:00+00:00", (3, 3, 3)),),
                    ),
                ),
            ),
            TeamSeed(
                name="Finance",
                employees=(
                    EmployeeSeed(
                        "Grace Kim",
                        "grace.kim@harbor.example",
                        (("2026-11-06T15:00:00+00:00", (6, 7, 8)),),
                    ),
                    EmployeeSeed(
                        "Hugo Lambert",
                        "hugo.lambert@harbor.example",
                        (("draft", (8, None, 2)),),
                    ),
                ),
            ),
            TeamSeed(
                name="Field",
                employees=(
                    EmployeeSeed(
                        "Nina Petrov",
                        "nina.petrov@harbor.example",
                        (("2026-12-02T15:00:00+00:00", (10, 10, 10)),),
                    ),
                    EmployeeSeed(
                        "Pablo Santos",
                        "pablo.santos@harbor.example",
                        (("2026-10-02T15:00:00+00:00", (1, 1, 1)),),
                    ),
                    EmployeeSeed(
                        "Ruth Keller",
                        "ruth.keller@harbor.example",
                        (("draft", (5, 5, 5)),),
                    ),
                    EmployeeSeed("Omar Farouk", "omar.farouk@harbor.example", ()),
                ),
            ),
        ),
    ),
)

_demo_password_hash: str | None = None


def demo_password_hash() -> str:
    global _demo_password_hash
    if _demo_password_hash is None:
        _demo_password_hash = hash_password(DEMO_PASSWORD)
    return _demo_password_hash


def _check_in(when: str, answers: Answers) -> CheckIn:
    connection, support, workload = answers
    if when == "draft":
        return CheckIn(
            status=CheckInStatus.draft,
            connection=connection,
            support=support,
            workload=workload,
        )
    submitted_at = datetime.fromisoformat(when)
    if connection is None or support is None or workload is None:
        raise ValueError("A submitted check-in needs all three answers")
    return CheckIn(
        status=CheckInStatus.submitted,
        connection=connection,
        support=support,
        workload=workload,
        score=score_answers(connection, support, workload),
        submitted_at=submitted_at,
        created_at=submitted_at,
        updated_at=submitted_at,
    )


def load_demo_data(session: Session) -> None:
    password_hash = demo_password_hash()
    for organization_seed in ORGANIZATIONS:
        organization = Organization(name=organization_seed.name)
        session.add(organization)
        session.add(
            User(
                organization=organization,
                team=None,
                name=organization_seed.hr_name,
                email=organization_seed.hr_email,
                password_hash=password_hash,
                role=UserRole.hr,
            )
        )
        for team_seed in organization_seed.teams:
            team = Team(organization=organization, name=team_seed.name)
            session.add(team)
            for employee_seed in team_seed.employees:
                employee = User(
                    organization=organization,
                    team=team,
                    name=employee_seed.name,
                    email=employee_seed.email,
                    password_hash=password_hash,
                    role=UserRole.employee,
                )
                employee.check_ins.extend(
                    _check_in(when, answers) for when, answers in employee_seed.events
                )
                session.add(employee)


def seed(session: Session) -> bool:
    """Insert the demo dataset once. Return whether rows were inserted."""
    already_seeded = session.scalar(select(func.count()).select_from(User))
    if already_seeded:
        return False
    load_demo_data(session)
    session.commit()
    return True


def main() -> None:
    with SessionLocal() as session:
        inserted = seed(session)
    print("Inserted demonstration data." if inserted else "Demonstration data already present.")


if __name__ == "__main__":
    main()
