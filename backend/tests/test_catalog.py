import json
from collections.abc import Generator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings
from app.database.session import Base, get_db
from app.main import app
from app.scanners.passive_http import PassiveHttpAdapter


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


def test_catalog_contains_all_automation_tiers(client: TestClient) -> None:
    resp = client.get("/api/v1/catalog/tests")
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 34
    tiers = {item["tier"] for item in items}
    assert {"A", "B", "C", "D", "E"} <= tiers
    ids = {item["id"] for item in items}
    assert {
        "sql_injection",
        "xss",
        "csrf",
        "ssrf",
        "xxe",
        "path_traversal",
        "lfi",
        "open_redirect",
        "idor_bola",
        "broken_access_control",
        "auth_session",
        "jwt_weaknesses",
        "cors_misconfig",
        "security_headers",
        "tls_misconfig",
        "file_upload",
        "info_disclosure",
        "api_security",
        "rate_limiting",
        "dependency_vulns",
        "exposed_secrets",
        "graphql_security",
        "websocket_security",
        "cloud_misconfig",
        "business_logic",
        "weak_cryptography",
        "container_security",
        "ssti",
        "nosql_ldap_xpath_injection",
        "crlf_header_injection",
        "mass_assignment",
        "command_injection",
        "insecure_deserialization",
        "port_service_inventory",
    } == ids


def test_test_plan_skips_unauthorized_and_human_dependent_checks(client: TestClient) -> None:
    target = client.post(
        "/api/v1/targets",
        json={
            "url": "http://localhost:3000",
            "organization_name": "Lab",
            "mode": "lab",
        },
    ).json()

    # passive_only target skips every test
    passive_plan = client.post(
        "/api/v1/catalog/plan", json={"target_id": target["id"]}
    ).json()
    assert passive_plan["eligible_count"] == 0
    assert passive_plan["skipped_count"] >= 25

    now = datetime.now(UTC)
    client.post(
        "/api/v1/authorizations",
        json={
            "target_id": target["id"],
            "evidence_reference": "internal://lab",
            "verified_by": "lab-owner",
            "valid_from": (now - timedelta(hours=1)).isoformat(),
            "expires_at": (now + timedelta(days=7)).isoformat(),
            "scope_rules": [
                {
                    "allowed_hosts": ["localhost"],
                    "allowed_paths": ["/"],
                    "excluded_paths": [],
                    "allowed_test_types": ["web_passive", "zap_baseline"],
                    "expires_at": (now + timedelta(days=7)).isoformat(),
                }
            ],
        },
    )

    plan = client.post(
        "/api/v1/catalog/plan",
        json={"target_id": target["id"], "has_test_accounts": False, "is_sandbox": False},
    ).json()
    eligible_ids = {item["id"] for item in plan["eligible_tests"]}
    skipped_map = {item["id"]: item["reason"] for item in plan["skipped_tests"]}
    assert "security_headers" in eligible_ids
    assert "xss" in eligible_ids
    assert "idor_bola" in skipped_map
    assert "business_logic" in skipped_map
    assert "ssrf" in skipped_map


def test_passive_http_parser_flags_headers_cors_banner_and_cookies() -> None:
    raw = json.dumps(
        {
            "url": "https://example.com/",
            "status_code": 200,
            "headers": {
                "Server": "nginx/1.24",
                "Access-Control-Allow-Origin": "*",
            },
            "set_cookies": ["session=abc123; Path=/"],
        }
    )
    findings = PassiveHttpAdapter().parse_output(raw)
    rule_ids = {f.rule_id for f in findings}
    assert "passive-missing-content-security-policy" in rule_ids
    assert "passive-missing-hsts" in rule_ids
    assert "passive-banner-server" in rule_ids
    assert "passive-cors-wildcard" in rule_ids
    assert "passive-cookie-flags-0" in rule_ids


def test_kill_switch_blocks_scan_execution(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = client.post(
        "/api/v1/targets",
        json={"url": "http://localhost:3000", "organization_name": "Lab", "mode": "lab"},
    ).json()
    now = datetime.now(UTC)
    client.post(
        "/api/v1/authorizations",
        json={
            "target_id": target["id"],
            "evidence_reference": "internal://lab",
            "verified_by": "lab-owner",
            "valid_from": (now - timedelta(hours=1)).isoformat(),
            "expires_at": (now + timedelta(days=7)).isoformat(),
            "scope_rules": [
                {
                    "allowed_hosts": ["localhost"],
                    "allowed_paths": ["/"],
                    "excluded_paths": [],
                    "allowed_test_types": ["web_passive"],
                    "expires_at": (now + timedelta(days=7)).isoformat(),
                }
            ],
        },
    )
    scan = client.post(
        "/api/v1/scans",
        json={
            "target_id": target["id"],
            "scanner_name": "passive_http",
            "test_type": "web_passive",
            "requested_url": "http://localhost:3000/",
        },
    ).json()

    monkeypatch.setattr(get_settings(), "kill_switch_active", True)
    exec_resp = client.post(f"/api/v1/scans/{scan['id']}/execute")
    assert exec_resp.status_code == 200
    assert exec_resp.json()["status"] == "blocked"
    assert "kill switch" in (exec_resp.json()["error_message"] or "").lower()
