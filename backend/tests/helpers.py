from app.seed import DEMO_PASSWORD
from fastapi.testclient import TestClient


def login(client: TestClient, email: str) -> dict:
    response = client.post(
        "/api/auth/login",
        json={"email": email, "password": DEMO_PASSWORD},
    )
    assert response.status_code == 200, response.text
    return response.json()


def team_id(client: TestClient, name: str) -> str:
    teams = client.get("/api/hr/summary").json()["teams"]
    matches = [team["id"] for team in teams if team["name"] == name]
    assert len(matches) == 1, teams
    return matches[0]
