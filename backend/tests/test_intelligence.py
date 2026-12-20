from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.session import Base, get_db
from app.main import app
from app.models.entities import (
    Finding,
    FindingSeverity,
    OperatingMode,
    ScanJob,
    ScanJobStatus,
    Target,
    TargetStatus,
)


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
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def _seed_target_with_findings(db_session: Session) -> tuple[Target, list[Finding]]:
    target = Target(
        canonical_url="http://localhost:3000/",
        hostname="localhost",
        owner_name="Lab Owner",
        organization_name="CyberSentinel Lab",
        mode=OperatingMode.LAB,
        status=TargetStatus.PASSIVE_ONLY,
    )
    db_session.add(target)
    db_session.flush()

    scan = ScanJob(
        target_id=target.id,
        scanner_name="zap",
        test_type="zap_baseline",
        profile="baseline",
        requested_url="http://localhost:3000/",
        status=ScanJobStatus.COMPLETED,
    )
    db_session.add(scan)
    db_session.flush()

    f1 = Finding(
        scan_job_id=scan.id,
        target_id=target.id,
        scanner_name="zap",
        rule_id="10021",
        title="Missing X-Content-Type-Options",
        description="Response missing nosniff header.",
        severity=FindingSeverity.LOW,
        confidence="medium",
        cwe_id="CWE-693",
        location="http://localhost:3000/",
    )
    f2 = Finding(
        scan_job_id=scan.id,
        target_id=target.id,
        scanner_name="semgrep",
        rule_id="10021",
        title="Duplicate Missing X-Content-Type-Options",
        description="Same missing header observed.",
        severity=FindingSeverity.LOW,
        confidence="high",
        cwe_id="CWE-693",
        location="http://localhost:3000/",
    )
    f3 = Finding(
        scan_job_id=scan.id,
        target_id=target.id,
        scanner_name="zap",
        rule_id="10038",
        title="Missing CSP Header",
        description="Content Security Policy not set.",
        severity=FindingSeverity.MEDIUM,
        confidence="medium",
        cwe_id="CWE-693",
        location="http://localhost:3000/login",
    )
    f_unknown = Finding(
        scan_job_id=scan.id,
        target_id=target.id,
        scanner_name="custom",
        rule_id="custom-001",
        title="Unmapped custom anomaly",
        description="No known CWE mapping.",
        severity=FindingSeverity.INFO,
        confidence="low",
        cwe_id=None,
        location="http://localhost:3000/health",
    )
    db_session.add_all([f1, f2, f3, f_unknown])
    db_session.commit()
    return target, [f1, f2, f3, f_unknown]


def test_knowledge_ingestion_provenance_and_eval_hit_rate(client: TestClient) -> None:
    docs = [
        {
            "source_name": "OWASP-Top-10",
            "source_version": "2021",
            "source_url": "https://owasp.org/Top10/A05_2021-Security_Misconfiguration/",
            "license_info": "CC BY-SA 4.0",
            "title": "Security Misconfiguration (CWE-693)",
            "content": (
                "Protection mechanism failure CWE-693 includes missing HTTP security headers "
                "such as X-Content-Type-Options and Content-Security-Policy."
            ),
            "tags": ["headers", "owasp"],
        },
        {
            "source_name": "CWE",
            "source_version": "4.14",
            "source_url": "https://cwe.mitre.org/data/definitions/89.html",
            "license_info": "MITRE CWE Terms",
            "title": "SQL Injection (CWE-89)",
            "content": (
                "Improper neutralization of special elements in SQL commands (CWE-89). "
                "Use parameterized queries and ORM bindings."
            ),
            "tags": ["sqli", "database"],
        },
    ]
    for doc in docs:
        resp = client.post("/api/v1/knowledge/documents", json=doc)
        assert resp.status_code == 201
        assert resp.json()["license_info"] == doc["license_info"]

    # Mini evaluation dataset: hit@1 must be 100% for these labeled queries
    eval_cases = [
        ("missing security headers", "CWE-693", "OWASP-Top-10"),
        ("sql parameterized queries", "CWE-89", "CWE"),
    ]
    hits = 0
    for query, cwe, expected_source in eval_cases:
        res = client.get(f"/api/v1/knowledge/search?q={query}&cwe_id={cwe}&limit=3")
        assert res.status_code == 200
        results = res.json()
        assert results
        if results[0]["source_name"] == expected_source:
            hits += 1
    assert hits / len(eval_cases) == 1.0


def test_correlation_risk_scoring_and_grounded_remediation(
    client: TestClient, db_session: Session
) -> None:
    target, findings = _seed_target_with_findings(db_session)
    f1, _, _, f_unknown = findings

    client.post(
        "/api/v1/knowledge/documents",
        json={
            "source_name": "OWASP-ASVS",
            "source_version": "4.0.3",
            "source_url": "https://owasp.org/www-project-application-security-verification-standard/",
            "license_info": "CC BY-SA 4.0",
            "title": "HTTP Security Headers (CWE-693)",
            "content": "Configure X-Content-Type-Options nosniff and CSP headers (CWE-693).",
            "tags": ["fastapi", "headers"],
        },
    )

    corr = client.post("/api/v1/findings/correlate", json={"target_id": target.id})
    assert corr.status_code == 200
    relations = corr.json()
    rel_types = {r["relation_type"] for r in relations}
    assert "duplicate" in rel_types
    assert "shared_root_cause" in rel_types

    rem = client.post(f"/api/v1/findings/{f1.id}/remediation?framework=fastapi")
    assert rem.status_code == 201
    rem_body = rem.json()
    assert rem_body["framework"] == "fastapi"
    assert rem_body["review_state"] == "proposed"
    assert "nosniff" in rem_body["recommendation"]
    assert len(rem_body["references"]) == 1
    assert rem_body["risk_factors"]["cwe_mapping"] == "CWE-693"
    assert float(rem_body["risk_score"]) > 0.0

    # Unknown CWE remains explicitly unknown
    unknown_rem = client.post(
        f"/api/v1/findings/{f_unknown.id}/remediation?framework=generic"
    )
    assert unknown_rem.status_code == 201
    assert unknown_rem.json()["risk_factors"]["cwe_mapping"] == "unknown"

    # Developer review transition
    review = client.patch(
        f"/api/v1/remediations/{rem_body['id']}/review",
        json={"review_state": "approved"},
    )
    assert review.status_code == 200
    assert review.json()["review_state"] == "approved"
