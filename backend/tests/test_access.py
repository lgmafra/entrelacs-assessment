from fastapi.testclient import TestClient
from tests.helpers import login


def test_anonymous_requests_are_rejected(client: TestClient) -> None:
    assert client.get("/api/check-ins").status_code == 401
    assert client.get("/api/hr/summary").status_code == 401
    assert client.get("/api/auth/me").status_code == 401


def test_unknown_and_wrong_passwords_share_one_error(client: TestClient) -> None:
    wrong = client.post(
        "/api/auth/login",
        json={"email": "jamie.lee@northwind.example", "password": "incorrect"},
    )
    missing = client.post(
        "/api/auth/login",
        json={"email": "nobody@northwind.example", "password": "incorrect"},
    )
    assert wrong.status_code == 401
    assert missing.status_code == 401
    assert wrong.json()["detail"] == missing.json()["detail"] == "Invalid email or password."


def test_session_follows_the_signed_in_person(client: TestClient) -> None:
    body = login(client, "alex.morgan@northwind.example")
    assert body["role"] == "hr"
    assert body["organization_name"] == "Northwind Labs"
    assert body["team_name"] is None
    assert client.get("/api/auth/me").json()["email"] == "alex.morgan@northwind.example"
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401


def test_employee_cannot_open_hr_summary(client: TestClient) -> None:
    login(client, "jamie.lee@northwind.example")
    response = client.get("/api/hr/summary")
    assert response.status_code == 403


def test_hr_cannot_open_individual_check_ins(client: TestClient) -> None:
    login(client, "jamie.lee@northwind.example")
    checkin_id = client.get("/api/check-ins").json()[0]["id"]
    assert client.post("/api/auth/logout").status_code == 204

    login(client, "alex.morgan@northwind.example")
    assert client.get("/api/check-ins").status_code == 403
    assert client.get(f"/api/check-ins/{checkin_id}").status_code == 403
    assert client.patch(f"/api/check-ins/{checkin_id}", json={"connection": 1}).status_code == 403


def test_employee_cannot_read_or_edit_someone_elses_check_in(client: TestClient) -> None:
    login(client, "jamie.lee@northwind.example")
    checkin_id = client.get("/api/check-ins").json()[0]["id"]
    assert client.post("/api/auth/logout").status_code == 204

    login(client, "nora.alvarez@northwind.example")
    response = client.get(f"/api/check-ins/{checkin_id}")
    assert response.status_code == 404
    assert "Jamie" not in response.text
    assert response.json()["detail"] == "Check-in not found."
    edited = client.patch(
        f"/api/check-ins/{checkin_id}",
        json={"connection": 1, "support": 1, "workload": 1},
    )
    assert edited.status_code == 404


def test_employee_cannot_read_another_organization(client: TestClient) -> None:
    login(client, "jamie.lee@northwind.example")
    own = client.get("/api/check-ins").json()
    assert client.post("/api/auth/logout").status_code == 204

    login(client, "sam.patel@harbor.example")
    foreign = client.get(f"/api/check-ins/{own[0]['id']}")
    assert foreign.status_code == 404
    visible = client.get("/api/check-ins").json()
    assert {item["id"] for item in visible}.isdisjoint({item["id"] for item in own})


def test_hr_cannot_query_another_organizations_team(client: TestClient) -> None:
    login(client, "riley.chen@harbor.example")
    operations = next(
        team["id"]
        for team in client.get("/api/hr/summary").json()["teams"]
        if team["name"] == "Operations"
    )
    assert client.post("/api/auth/logout").status_code == 204

    login(client, "alex.morgan@northwind.example")
    response = client.get("/api/hr/summary", params={"team_id": operations})
    assert response.status_code == 404
    assert "Harbor" not in response.text


def test_hr_summary_contains_no_individual_data(client: TestClient) -> None:
    login(client, "alex.morgan@northwind.example")
    payload = client.get("/api/hr/summary").json()
    forbidden = {
        "employee_id",
        "user_id",
        "email",
        "connection",
        "support",
        "workload",
        "password",
        "answers",
    }

    def walk(value: object) -> None:
        if isinstance(value, dict):
            assert forbidden.isdisjoint(value)
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(payload)
    assert "@" not in client.get("/api/hr/summary").text
