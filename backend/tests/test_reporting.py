from decimal import Decimal

from app.domain.scoring import format_tenth, score_answers
from fastapi.testclient import TestClient
from tests.helpers import login, team_id

Answers = tuple[int, int, int]


def average(answers: list[Answers]) -> str:
    total = sum((score_answers(*item) for item in answers), Decimal(0))
    return format_tenth(total / Decimal(len(answers)))


def test_northwind_uses_the_latest_submitted_check_in_in_november(client: TestClient) -> None:
    login(client, "alex.morgan@northwind.example")
    body = client.get("/api/hr/summary").json()
    latest = [
        (8, 7, 9),
        (6, 6, 6),
        (7, 7, 7),
        (9, 9, 9),
        (5, 5, 8),
        (10, 10, 10),
        (5, 5, 5),
        (8, 8, 8),
        (2, 2, 2),
    ]
    assert body["reporting_month"] == "2026-11"
    assert body["reporting_month_label"] == "November 2026"
    assert body["organization_name"] == "Northwind Labs"
    assert body["team_name"] is None
    assert body["eligible_count"] == 13
    assert body["respondent_count"] == 9
    assert body["participation_percent"] == "69.2"
    assert body["participation_percent"] == format_tenth(Decimal(9) * Decimal(100) / Decimal(13))
    assert body["average_status"] == "available"
    assert body["average_score"] == average(latest)
    assert body["average_score"] == "67.8"


def test_design_ignores_jamies_older_submissions(client: TestClient) -> None:
    login(client, "alex.morgan@northwind.example")
    body = client.get("/api/hr/summary", params={"team_id": team_id(client, "Design")}).json()
    latest = [(8, 7, 9), (6, 6, 6), (7, 7, 7), (9, 9, 9), (5, 5, 8), (10, 10, 10)]
    stale = [(4, 4, 4), (6, 6, 6), (7, 7, 7), (9, 9, 9), (5, 5, 8), (10, 10, 10)]
    assert body["team_name"] == "Design"
    assert body["eligible_count"] == 6
    assert body["respondent_count"] == 6
    assert body["participation_percent"] == "100.0"
    assert body["average_status"] == "available"
    assert body["average_score"] == average(latest) == "76.7"
    assert body["average_score"] != average(stale)


def test_support_hides_the_average_below_five_respondents(client: TestClient) -> None:
    login(client, "alex.morgan@northwind.example")
    body = client.get("/api/hr/summary", params={"team_id": team_id(client, "Support")}).json()
    assert body["eligible_count"] == 4
    assert body["respondent_count"] == 3
    assert body["participation_percent"] == "75.0"
    assert body["average_score"] is None
    assert body["average_status"] == "insufficient_responses"


def test_research_ignores_drafts_and_october_submissions(client: TestClient) -> None:
    login(client, "alex.morgan@northwind.example")
    body = client.get("/api/hr/summary", params={"team_id": team_id(client, "Research")}).json()
    assert body["eligible_count"] == 3
    assert body["respondent_count"] == 0
    assert body["participation_percent"] == "0.0"
    assert body["average_score"] is None
    assert body["average_status"] == "insufficient_responses"


def test_archive_reports_that_nobody_is_eligible(client: TestClient) -> None:
    login(client, "alex.morgan@northwind.example")
    body = client.get("/api/hr/summary", params={"team_id": team_id(client, "Archive")}).json()
    assert body["eligible_count"] == 0
    assert body["respondent_count"] == 0
    assert body["participation_percent"] is None
    assert body["average_score"] is None
    assert body["average_status"] == "no_eligible_employees"


def test_operations_ignores_an_older_score_and_a_newer_draft(client: TestClient) -> None:
    login(client, "riley.chen@harbor.example")
    body = client.get("/api/hr/summary", params={"team_id": team_id(client, "Operations")}).json()
    latest = [(7, 8, 9), (7, 8, 6), (4, 5, 6), (9, 8, 7), (3, 3, 3)]
    with_old_sam = [(10, 10, 10), (7, 8, 6), (4, 5, 6), (9, 8, 7), (3, 3, 3)]
    with_quinn_draft = [(7, 8, 9), (1, 1, 1), (4, 5, 6), (9, 8, 7), (3, 3, 3)]
    assert body["eligible_count"] == 5
    assert body["respondent_count"] == 5
    assert body["participation_percent"] == "100.0"
    assert body["average_score"] == average(latest) == "62.0"
    assert body["average_score"] != average(with_old_sam)
    assert body["average_score"] != average(with_quinn_draft)


def test_field_ignores_check_ins_outside_november(client: TestClient) -> None:
    login(client, "riley.chen@harbor.example")
    body = client.get("/api/hr/summary", params={"team_id": team_id(client, "Field")}).json()
    assert body["eligible_count"] == 4
    assert body["respondent_count"] == 0
    assert body["participation_percent"] == "0.0"
    assert body["average_score"] is None
    assert body["average_status"] == "insufficient_responses"


def test_harbor_organization_rolls_the_same_rules_up(client: TestClient) -> None:
    login(client, "riley.chen@harbor.example")
    body = client.get("/api/hr/summary").json()
    latest = [(7, 8, 9), (7, 8, 6), (4, 5, 6), (9, 8, 7), (3, 3, 3), (6, 7, 8)]
    assert body["eligible_count"] == 11
    assert body["respondent_count"] == 6
    assert body["participation_percent"] == "54.5"
    assert body["average_status"] == "available"
    assert body["average_score"] == average(latest) == "63.3"


def test_unknown_team_is_hidden(client: TestClient) -> None:
    login(client, "alex.morgan@northwind.example")
    response = client.get(
        "/api/hr/summary",
        params={"team_id": "00000000-0000-0000-0000-000000000000"},
    )
    assert response.status_code == 404
    assert response.json()["detail"] == "Team not found."
