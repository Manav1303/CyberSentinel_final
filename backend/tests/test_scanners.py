import json
from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.session import Base, get_db
from app.main import app
from app.models.entities import FindingSeverity
from app.scanners.base import NormalizedFinding, ScannerExecutionResult
from app.scanners.gitleaks import GitleaksAdapter
from app.scanners.semgrep import SemgrepAdapter
from app.scanners.trivy import TrivyAdapter
from app.scanners.zap import ZapAdapter
from app.services import scan_service


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client(
    db_session: Session, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    monkeypatch.setattr(scan_service, "EVIDENCE_DIR", tmp_path / "evidence")
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def _create_authorized_lab_target(client: TestClient) -> tuple[str, str]:
    target_resp = client.post(
        "/api/v1/targets",
        json={
            "url": "http://localhost:3000",
            "owner_name": "Lab Owner",
            "organization_name": "CyberSentinel Lab",
            "mode": "lab",
        },
    )
    assert target_resp.status_code == 201
    target_id = target_resp.json()["id"]

    now = datetime.now(UTC)
    auth_resp = client.post(
        "/api/v1/authorizations",
        json={
            "target_id": target_id,
            "evidence_reference": "internal://lab-ownership/juice-shop",
            "verified_by": "lab-owner",
            "valid_from": (now - timedelta(hours=1)).isoformat(),
            "expires_at": (now + timedelta(days=7)).isoformat(),
            "scope_rules": [
                {
                    "allowed_hosts": ["localhost"],
                    "allowed_paths": ["/"],
                    "excluded_paths": [],
                    "allowed_test_types": ["zap_baseline", "web_passive"],
                    "max_requests_per_minute": 30,
                    "max_concurrency": 2,
                    "expires_at": (now + timedelta(days=7)).isoformat(),
                }
            ],
        },
    )
    assert auth_resp.status_code == 201
    return target_id, auth_resp.json()["id"]


def test_scanner_parsers_normalize_findings() -> None:
    zap_json = json.dumps(
        {
            "site": [
                {
                    "@name": "http://localhost:3000",
                    "alerts": [
                        {
                            "pluginid": "10021",
                            "name": "X-Content-Type-Options Header Missing",
                            "desc": "Missing header",
                            "riskdesc": "Low (Medium)",
                            "confidence": "Medium",
                            "cweid": "693",
                            "solution": "Set X-Content-Type-Options: nosniff",
                            "instances": [{"uri": "http://localhost:3000/"}],
                        }
                    ],
                }
            ]
        }
    )
    zap_findings = ZapAdapter().parse_output(zap_json)
    assert len(zap_findings) == 1
    assert zap_findings[0].severity == FindingSeverity.LOW
    assert zap_findings[0].cwe_id == "CWE-693"

    semgrep_json = json.dumps(
        {
            "results": [
                {
                    "check_id": "python.lang.security.sql-injection",
                    "path": "app/db.py",
                    "start": {"line": 42},
                    "extra": {
                        "message": "Potential SQL injection",
                        "severity": "ERROR",
                        "metadata": {"cwe": ["CWE-89: SQL Injection"], "confidence": "HIGH"},
                    },
                }
            ]
        }
    )
    semgrep_findings = SemgrepAdapter().parse_output(semgrep_json)
    assert len(semgrep_findings) == 1
    assert semgrep_findings[0].severity == FindingSeverity.HIGH
    assert semgrep_findings[0].cwe_id == "CWE-89"
    assert semgrep_findings[0].location == "app/db.py:42"

    trivy_json = json.dumps(
        {
            "Results": [
                {
                    "Target": "requirements.txt",
                    "Vulnerabilities": [
                        {
                            "VulnerabilityID": "CVE-2024-0001",
                            "PkgName": "demo-pkg",
                            "InstalledVersion": "1.0.0",
                            "FixedVersion": "1.0.2",
                            "Severity": "CRITICAL",
                            "Title": "Critical demo flaw",
                            "Description": "Example advisory",
                            "CweIDs": ["CWE-502"],
                        }
                    ],
                }
            ]
        }
    )
    trivy_findings = TrivyAdapter().parse_output(trivy_json)
    assert len(trivy_findings) == 1
    assert trivy_findings[0].severity == FindingSeverity.CRITICAL
    assert trivy_findings[0].cve_id == "CVE-2024-0001"

    gitleaks_json = json.dumps(
        [
            {
                "RuleID": "generic-api-key",
                "Description": "Detected API key",
                "File": "config.py",
                "StartLine": 10,
            }
        ]
    )
    gitleaks_findings = GitleaksAdapter().parse_output(gitleaks_json)
    assert len(gitleaks_findings) == 1
    assert gitleaks_findings[0].cwe_id == "CWE-798"


def test_list_scanners_endpoint(client: TestClient) -> None:
    resp = client.get("/api/v1/scanners")
    assert resp.status_code == 200
    names = {s["name"] for s in resp.json()}
    assert {"zap", "nmap", "semgrep", "trivy", "gitleaks"} <= names


def test_nmap_parser_and_safety_guards() -> None:
    from app.scanners.base import ScannerExecutionError
    from app.scanners.nmap import NmapAdapter

    adapter = NmapAdapter()
    sample_xml = """<?xml version="1.0"?>
    <nmaprun>
      <host>
        <address addr="127.0.0.1" addrtype="ipv4"/>
        <ports>
          <port protocol="tcp" portid="3000">
            <state state="open"/>
            <service name="http" product="Node.js" version="18"/>
          </port>
          <port protocol="tcp" portid="22">
            <state state="closed"/>
          </port>
        </ports>
      </host>
    </nmaprun>"""
    findings = adapter.parse_output(sample_xml)
    assert len(findings) == 1
    assert findings[0].rule_id == "nmap-open-port-3000-tcp"
    assert findings[0].location == "127.0.0.1:3000/tcp"

    with pytest.raises(ScannerExecutionError, match="DTD/ENTITY"):
        adapter.parse_output("<!DOCTYPE foo><nmaprun/>")

    with pytest.raises(ScannerExecutionError, match="CIDR"):
        adapter.build_command("http://192.168.1.0/24", "baseline", max_requests_per_minute=20)


def test_scan_blocked_for_passive_only_target(client: TestClient) -> None:
    target_resp = client.post(
        "/api/v1/targets",
        json={
            "url": "http://localhost:3000",
            "owner_name": "Lab Owner",
            "organization_name": "CyberSentinel Lab",
            "mode": "lab",
        },
    )
    target_id = target_resp.json()["id"]

    scan_resp = client.post(
        "/api/v1/scans",
        json={
            "target_id": target_id,
            "scanner_name": "zap",
            "test_type": "zap_baseline",
            "requested_url": "http://localhost:3000/",
        },
    )
    assert scan_resp.status_code == 403


def test_scan_revalidates_authorization_at_execution_time(client: TestClient) -> None:
    target_id, auth_id = _create_authorized_lab_target(client)

    scan_resp = client.post(
        "/api/v1/scans",
        json={
            "target_id": target_id,
            "scanner_name": "zap",
            "test_type": "zap_baseline",
            "requested_url": "http://localhost:3000/",
        },
    )
    assert scan_resp.status_code == 201
    scan_id = scan_resp.json()["id"]

    # Revoke authorization AFTER queuing job, BEFORE execution
    client.post(f"/api/v1/authorizations/{auth_id}/revoke")

    exec_resp = client.post(f"/api/v1/scans/{scan_id}/execute")
    assert exec_resp.status_code == 200
    assert exec_resp.json()["status"] == "blocked"
    assert "revoked" in (exec_resp.json()["error_message"] or "")


def test_scan_execute_stores_evidence_and_findings(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    target_id, _ = _create_authorized_lab_target(client)

    scan_resp = client.post(
        "/api/v1/scans",
        json={
            "target_id": target_id,
            "scanner_name": "zap",
            "test_type": "zap_baseline",
            "requested_url": "http://localhost:3000/",
        },
    )
    scan_id = scan_resp.json()["id"]

    fake_result = ScannerExecutionResult(
        scanner_name="zap",
        scanner_version="2.15.0",
        raw_output='{"site": []}',
        findings=[
            NormalizedFinding(
                scanner_name="zap",
                rule_id="10021",
                title="Missing X-Content-Type-Options",
                description="Header missing",
                severity=FindingSeverity.LOW,
                confidence="medium",
                location="http://localhost:3000/",
                cwe_id="CWE-693",
                remediation_hint="Add nosniff header",
            )
        ],
    )

    monkeypatch.setattr(ZapAdapter, "execute", lambda self, *args, **kwargs: fake_result)

    exec_resp = client.post(f"/api/v1/scans/{scan_id}/execute")
    assert exec_resp.status_code == 200
    assert exec_resp.json()["status"] == "completed"
    assert exec_resp.json()["scanner_version"] == "2.15.0"

    evidence = client.get(f"/api/v1/scans/{scan_id}/evidence")
    assert evidence.status_code == 200
    assert len(evidence.json()) == 1
    assert len(evidence.json()[0]["sha256_hash"]) == 64

    findings = client.get(f"/api/v1/findings?scan_job_id={scan_id}")
    assert findings.status_code == 200
    assert len(findings.json()) == 1
    assert findings.json()[0]["cwe_id"] == "CWE-693"


def test_scan_cancellation(client: TestClient) -> None:
    target_id, _ = _create_authorized_lab_target(client)
    scan_resp = client.post(
        "/api/v1/scans",
        json={
            "target_id": target_id,
            "scanner_name": "zap",
            "test_type": "zap_baseline",
            "requested_url": "http://localhost:3000/",
        },
    )
    scan_id = scan_resp.json()["id"]

    cancel_resp = client.post(f"/api/v1/scans/{scan_id}/cancel")
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "cancelled"


def test_evidence_store_blocks_path_traversal() -> None:
    with pytest.raises(scan_service.ScanPolicyError):
        scan_service._store_raw_evidence("../evil", "{}")


def test_minimal_subprocess_env_excludes_secrets(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.scanners.base import _minimal_subprocess_env

    monkeypatch.setenv("OPENAI_API_KEY", "sk-secret-do-not-leak")
    monkeypatch.setenv("DATABASE_URL", "postgresql://secret")
    env = _minimal_subprocess_env()
    assert "OPENAI_API_KEY" not in env
    assert "DATABASE_URL" not in env
