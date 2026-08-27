from fastapi.testclient import TestClient

from gateloop.api import create_app


def test_health_demo_and_task_timeline(tmp_path):
    client = TestClient(create_app(tmp_path / "state", tmp_path / "workspace"))
    assert client.get("/health").json()["status"] == "ok"
    response = client.post("/api/demo")
    assert response.status_code == 201
    task = response.json()
    assert task["status"] == "succeeded"
    detail = client.get(f"/api/tasks/{task['id']}").json()
    assert any(event["kind"] == "governance.decision" for event in detail["events"])


def test_real_task_requires_credential(tmp_path):
    client = TestClient(create_app(tmp_path / "state", tmp_path / "workspace"))
    response = client.post("/api/tasks", json={"goal": "do work"})
    assert response.status_code == 409


def test_credential_and_memory_endpoints(tmp_path):
    client = TestClient(create_app(tmp_path / "state", tmp_path / "workspace"))
    assert (
        client.put("/api/credentials/openai", json={"secret": "sk-secret-value"}).json()["status"]
        == "configured"
    )
    status = client.get("/api/credentials/openai").json()
    assert status == {"provider": "openai", "status": "configured"}
    assert "secret" not in status
    assert client.delete("/api/credentials/openai").json()["status"] == "not_configured"
    client.put("/api/memories", json={"key": "testing", "content": "always use pytest", "tags": "python"})
    assert client.get("/api/memories?q=pytest").json()[0]["key"] == "testing"
