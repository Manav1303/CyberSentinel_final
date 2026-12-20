from fastapi.testclient import TestClient

from app.api.v1 import health as health_module
from app.main import app


def test_health_ok(monkeypatch) -> None:
    monkeypatch.setattr(health_module, "check_database_health", lambda: (True, None))
    client = TestClient(app)

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
    assert body["service"] == "CyberSentinel API"


def test_health_degraded_when_db_unavailable(monkeypatch) -> None:
    monkeypatch.setattr(
        health_module, "check_database_health", lambda: (False, "OperationalError")
    )
    client = TestClient(app)

    response = client.get("/api/v1/health")

    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["database"] == "unavailable"
