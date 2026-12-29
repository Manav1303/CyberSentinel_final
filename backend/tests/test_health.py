import json
from math import isfinite
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api.v1 import health as health_module
from app.api.v1.metrics import prometheus_metrics
from app.database.session import Base
from app.main import app


def test_overview_panels_match_exported_metrics():
    path = Path(__file__).resolve().parents[2] / "monitoring" / "grafana-dashboard.json"
    panels = json.loads(path.read_text(encoding="utf8"))["panels"]
    assert len(panels) == len({panel["id"] for panel in panels}) == 6
    expressions = []
    for panel in panels:
        target, = panel["targets"]
        assert not target.get("hide")
        expressions.append(target["expr"])
    engine = create_engine("sqlite://")
    try:
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            body = prometheus_metrics(db).body.decode()
    finally:
        engine.dispose()
    values = {}
    for line in body.splitlines():
        if line and not line.startswith("#"):
            name, value = line.split()
            assert name not in values
            values[name] = float(value)
    assert len(values) == 6 and set(expressions) == set(values)
    assert all(isfinite(value) and value >= 0 for value in values.values())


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
