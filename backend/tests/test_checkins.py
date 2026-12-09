from app.domain.scoring import format_tenth, score_answers
from fastapi.testclient import TestClient
from tests.helpers import login


def test_saved_draft_is_still_there_after_signing_in_again(client: TestClient) -> None:
    login(client, "jamie.lee@northwind.example")
    checkins = client.get("/api/check-ins").json()
    draft = next(item for item in checkins if item["status"] == "draft")
    assert draft["connection"] == 1
    assert draft["support"] is None
    assert draft["workload"] == 3
    assert draft["score"] is None
    assert {item["score"] for item in checkins} == {"80.0", "40.0", "20.0", None}

    assert client.post("/api/auth/logout").status_code == 204
    login(client, "jamie.lee@northwind.example")
    resumed = client.get(f"/api/check-ins/{draft['id']}").json()
    assert resumed["connection"] == 1
    assert resumed["workload"] == 3


def test_server_scores_a_submission_and_then_locks_it(client: TestClient) -> None:
    login(client, "omar.farouk@harbor.example")
    created = client.post("/api/check-ins")
    assert created.status_code == 201
    checkin_id = created.json()["id"]
    assert client.post("/api/check-ins").status_code == 409

    saved = client.patch(
        f"/api/check-ins/{checkin_id}",
        json={"connection": 1, "support": 1, "workload": 2},
    )
    assert saved.status_code == 200
    assert saved.json()["score"] is None

    rejected_score = client.post(
        f"/api/check-ins/{checkin_id}/submit",
        json={"connection": 1, "support": 1, "workload": 2, "score": "100.0"},
    )
    assert rejected_score.status_code == 422

    submitted = client.post(f"/api/check-ins/{checkin_id}/submit")
    assert submitted.status_code == 200
    body = submitted.json()
    assert body["status"] == "submitted"
    assert body["score"] == "13.3"
    assert body["score"] == format_tenth(score_answers(1, 1, 2))

    assert client.patch(f"/api/check-ins/{checkin_id}", json={"connection": 10}).status_code == 409
    assert client.post(f"/api/check-ins/{checkin_id}/submit").status_code == 409
    assert client.get(f"/api/check-ins/{checkin_id}").json()["score"] == "13.3"


def test_rejected_submit_keeps_the_answers_already_entered(client: TestClient) -> None:
    login(client, "omar.farouk@harbor.example")
    checkin_id = client.post("/api/check-ins").json()["id"]
    response = client.post(
        f"/api/check-ins/{checkin_id}/submit",
        json={"connection": 4, "support": None, "workload": None},
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "Answer all three questions before submitting."

    stored = client.get(f"/api/check-ins/{checkin_id}").json()
    assert stored["status"] == "draft"
    assert stored["connection"] == 4
    assert stored["support"] is None
    assert stored["workload"] is None
    assert stored["score"] is None


def test_answers_outside_the_scale_are_not_stored(client: TestClient) -> None:
    login(client, "omar.farouk@harbor.example")
    checkin_id = client.post("/api/check-ins").json()["id"]
    response = client.patch(f"/api/check-ins/{checkin_id}", json={"connection": 11})
    assert response.status_code == 422
    assert client.get(f"/api/check-ins/{checkin_id}").json()["connection"] is None
