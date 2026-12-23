import json
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.session import Base, get_db
from app.main import app


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session: Session = TestingSessionLocal()

    def override_get_db() -> Generator[Session, None, None]:
        yield session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    session.close()
    Base.metadata.drop_all(bind=engine)


def test_metrics_endpoint_exposes_prometheus_format_without_secrets(
    client: TestClient,
) -> None:
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert "text/plain" in resp.headers["content-type"]
    assert "cybersentinel_targets_total 0" in resp.text
    assert "cybersentinel_findings_total 0" in resp.text
    assert "OPENAI_API_KEY" not in resp.text
    assert "change-me-local-only" not in resp.text
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["x-frame-options"] == "DENY"


def test_grafana_panels_reference_exported_metrics(client: TestClient) -> None:
    dashboard = Path(__file__).resolve().parents[2] / "monitoring" / "grafana-dashboard.json"
    panels = json.loads(dashboard.read_text(encoding="utf-8"))["panels"]
    response = client.get("/metrics")
    assert response.status_code == 200
    exported = {
        line.split()[0] for line in response.text.splitlines() if line.startswith("cybersentinel_")
    }
    assert panels
    for panel in panels:
        assert panel["targets"]
        for target in panel["targets"]:
            assert target["expr"] in exported


def test_retest_blocked_for_passive_only_target(client: TestClient) -> None:
    target = client.post(
        "/api/v1/targets",
        json={
            "url": "http://localhost:3000",
            "owner_name": "Lab Owner",
            "organization_name": "CyberSentinel Lab",
            "mode": "lab",
        },
    ).json()
    resp = client.post(f"/api/v1/targets/{target['id']}/retest")
    assert resp.status_code == 403
