from fastapi.testclient import TestClient

from app.main import app


def test_emergency_report_routes_and_coordinates() -> None:
    client = TestClient(app)
    response = client.post(
        "/api/emergency/report",
        json={"description": "A person has severe chest pain", "category": "medical", "language": "en-IN"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["category"] == "medical"
    assert "hospital_finder" in body["selected_agents"]
    assert body["assistance"]["database_status"] == "not_persisted"
    assert body["assistance"]["recommended_actions"]


def test_emergency_report_returns_category_specific_agent_guidance() -> None:
    client = TestClient(app)
    response = client.post(
        "/api/emergency/report",
        json={"description": "Someone is following me and I feel unsafe", "category": "women_safety"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["category"] == "women_safety"
    assert "communication" in body["selected_agents"]
    assert any("public place" in action for action in body["assistance"]["recommended_actions"])
