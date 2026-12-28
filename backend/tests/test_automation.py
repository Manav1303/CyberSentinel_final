import re
from collections.abc import Generator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.session import Base, get_db
from app.main import app
from app.models.entities import (
    Evidence,
    Finding,
    FindingSeverity,
    OperatingMode,
    ScanJob,
    ScanJobStatus,
    Target,
    TargetStatus,
)
from app.services import report_service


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

    monkeypatch.setattr(report_service, "REPORTS_DIR", tmp_path / "reports")
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def _seed_target_and_finding(db_session: Session) -> tuple[Target, Finding]:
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

    finding = Finding(
        scan_job_id=scan.id,
        target_id=target.id,
        scanner_name="zap",
        rule_id="10021",
        title="Missing Security Header",
        description="Header missing.",
        severity=FindingSeverity.LOW,
        confidence="medium",
        cwe_id="CWE-693",
        location="http://localhost:3000/",
    )
    db_session.add(finding)
    db_session.commit()
    return target, finding


def test_passive_discovery_separates_dates_and_never_creates_scans(
    client: TestClient,
) -> None:
    reg = datetime(2026, 1, 1, tzinfo=UTC)
    seen = datetime(2026, 2, 1, tzinfo=UTC)
    est = datetime(2026, 2, 10, tzinfo=UTC)

    obs1 = client.post(
        "/api/v1/discovery/observations",
        json={
            "domain": "NEW-EXAMPLE.COM.",
            "source_name": "ct-logs",
            "registered_at": reg.isoformat(),
            "first_seen_at": seen.isoformat(),
            "launch_estimate": est.isoformat(),
            "launch_estimate_source": "first-http-200",
            "launch_estimate_confidence": "medium",
            "technology_fingerprints": ["nginx", "react"],
            "public_security_contact": "security@new-example.com",
        },
    )
    assert obs1.status_code == 201
    assert obs1.json()["domain"] == "new-example.com"

    # Re-observation preserves earliest first_seen_at
    obs2 = client.post(
        "/api/v1/discovery/observations",
        json={"domain": "new-example.com", "source_name": "rdap"},
    )
    assert obs2.status_code == 201
    assert obs2.json()["first_seen_at"] == obs1.json()["first_seen_at"]

    # Discovery MUST NOT create targets or scan jobs
    assert client.get("/api/v1/targets").json() == []
    assert client.get("/api/v1/scans").json() == []


def test_pdf_report_generation_and_posture_snapshot(
    client: TestClient, db_session: Session, tmp_path: Path
) -> None:
    target, _ = _seed_target_and_finding(db_session)

    rep = client.post("/api/v1/reports", json={"target_id": target.id, "report_type": "executive"})
    assert rep.status_code == 201
    body = rep.json()
    assert body["version"] == 1
    assert len(body["sha256_hash"]) == 64

    pdf_files = list((tmp_path / "reports").glob("*.pdf"))
    assert len(pdf_files) == 1
    assert pdf_files[0].read_bytes().startswith(b"%PDF-1.4")

    snap = client.post(f"/api/v1/posture/{target.id}/snapshots")
    assert snap.status_code == 201
    assert snap.json()["total_findings"] == 1
    assert snap.json()["low_count"] == 1

    # Download endpoint returns valid PDF bytes safely
    dl = client.get(f"/api/v1/reports/{body['id']}/download")
    assert dl.status_code == 200
    assert dl.headers["content-type"] == "application/pdf"
    assert dl.content.startswith(b"%PDF-1.4")

    # Reject javascript: scheme in security_policy_url (XSS hardening for Phase 7 UI)
    bad_obs = client.post(
        "/api/v1/discovery/observations",
        json={
            "domain": "xss-check.example.com",
            "source_name": "manual",
            "security_policy_url": "javascript:alert(1)",
        },
    )
    assert bad_obs.status_code == 422


def test_disclosure_blocks_unapproved_send(client: TestClient, db_session: Session) -> None:
    _, finding = _seed_target_and_finding(db_session)

    draft = client.post(
        "/api/v1/disclosures",
        json={
            "finding_id": finding.id,
            "recipient": "security@example.com",
            "subject": "Security Finding Draft",
            "body": "Evidence-backed draft awaiting human review.",
        },
    )
    assert draft.status_code == 201
    disc_id = draft.json()["id"]
    assert draft.json()["status"] == "draft"

    # Attempt to send without approval MUST be blocked (403)
    blocked = client.post(f"/api/v1/disclosures/{disc_id}/send")
    assert blocked.status_code == 403

    # Approve explicitly, then send
    approved = client.post(
        f"/api/v1/disclosures/{disc_id}/approve",
        json={"approved_by": "security-lead@cybersentinel.local"},
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    sent = client.post(f"/api/v1/disclosures/{disc_id}/send")
    assert sent.status_code == 200
    assert sent.json()["status"] == "sent"


def test_complete_pdf_export(client: TestClient, db_session: Session) -> None:
    target, first = _seed_target_and_finding(db_session)
    findings = [first]
    for i in range(1, 30):
        finding = Finding(
            target_id=target.id,
            scan_job_id=first.scan_job_id,
            scanner_name="fixture",
            rule_id=str(i),
            severity=FindingSeverity.LOW,
            title=f"Caf\u00e9 \u2013 Z\u00fcrich ({i})",
            description="Private fixture detail",
            confidence="medium",
            location="https://example.test/" + "W" * 250 + f"/end-{i:02}",
        )
        db_session.add(finding)
        findings.append(finding)
    db_session.commit()
    response = client.post(
        "/api/v1/reports",
        json={
            "target_id": target.id,
            "report_type": "executive",
        },
    )
    assert response.status_code == 201
    download = client.get(f"/api/v1/reports/{response.json()['id']}/download")
    pages = re.findall(rb"\nstream\n(.*?)\nendstream", download.content, re.S)
    assert len(pages) > 1
    texts = [
        "\n".join(
            bytes.fromhex(token.decode()).decode("cp1252")
            for token in re.findall(rb"<([A-F0-9]+)> Tj", page)
        )
        for page in pages
    ]
    for number, text in enumerate(texts, 1):
        assert f"Page {number}" in text
    combined = "".join(texts)
    assert combined.count("Evidence ID: not linked") == 30
    assert "Total Findings: 30" in combined
    assert "Caf\u00e9 \u2013 Z\u00fcrich (29)" in combined
    assert "Private fixture detail" not in combined
    assert "Limitations:" in texts[-1]
    for finding in findings:
        (page,) = [text for text in texts if finding.id in text]
        assert combined.count(finding.id) == 1
        assert finding.location in "".join(page.split())
        assert "Confidence: medium" in page


def test_oversized_pdf_record_and_unicode_fallback() -> None:
    pdf = report_service.build_simple_pdf("Report", ["W" * 8500, "\u6771"])
    assert b"/Count 3" in pdf
    assert b"/ActualText <FEFF6771>" in pdf
    assert b"[U+6771]".hex().upper().encode() in pdf
    chunks = re.findall(rb"<([A-F0-9]+)> Tj", pdf)
    assert all(len(chunk) <= 170 for chunk in chunks)
    assert sum(bytes.fromhex(c.decode()).count(b"W") for c in chunks) == 8500
    for index, offset in enumerate(re.findall(rb"(\d{10}) 00000 n", pdf), 1):
        assert pdf[int(offset) :].startswith(f"{index} 0 obj".encode())


def test_dashboard_reads(client: TestClient, db_session: Session, monkeypatch) -> None:
    from app.database import session

    monkeypatch.setattr(session, "engine", db_session.get_bind())
    for route in (
        "health",
        "targets",
        "scanners",
        "scans",
        "findings",
        "reports",
        "disclosures",
        "audit-logs",
        "agents/runs",
        "authorizations",
        "catalog/tests",
    ):
        response = client.get(f"/api/v1/{route}", headers={"Origin": "http://127.0.0.1:5173"})
        assert response.status_code == 200, route
        assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"


def test_synthetic_report_round_trip(client: TestClient, db_session: Session) -> None:
    import hashlib

    target, finding = _seed_target_and_finding(db_session)
    target_id, finding_id = target.id, finding.id
    evidence = Evidence(
        scan_job_id=finding.scan_job_id,
        storage_reference="private-fixture-path",
        sha256_hash=hashlib.sha256(b"fixture").hexdigest(),
    )
    db_session.add(evidence)
    db_session.flush()
    evidence_id = evidence.id
    finding.evidence_id = evidence_id
    db_session.commit()
    for version in (1, 2):
        if version == 2:
            change = client.patch(
                f"/api/v1/findings/{finding_id}/status",
                json={"previous": "open", "status": "resolved", "reason": "Fixture reviewed"},
            )
            assert change.status_code == 200
        response = client.post(
            "/api/v1/reports",
            json={
                "target_id": target_id,
                "report_type": "executive",
            },
        )
        assert response.status_code == 201
        report = response.json()
        db_session.expunge_all()
        assert client.get(f"/api/v1/targets/{target_id}").json()["status"] == "passive_only"
        assert client.get("/api/v1/findings").json()[0]["id"] == finding_id
        records = client.get("/api/v1/reports").json()
        assert report in records and len(records) == version
        assert report["version"] == version
        pdf = client.get(f"/api/v1/reports/{report['id']}/download").content
        assert hashlib.sha256(pdf).hexdigest() == report["sha256_hash"]
        text = "\n".join(
            bytes.fromhex(token.decode()).decode("cp1252")
            for token in re.findall(rb"<([A-F0-9]+)> Tj", pdf)
        )
        assert finding_id in text
        assert f"Target ID: {target_id}" in text
        assert f"Evidence ID: {evidence_id}" in text
        assert "Evidence links: 1 linked, 0 missing" in text
        assert "private-fixture-path" not in text
        assert ("Status: open" if version == 1 else "Status: resolved") in text
        if version == 1:
            first_id, first_pdf = report["id"], pdf
    assert client.get(f"/api/v1/reports/{first_id}/download").content == first_pdf


def test_roles_and_remediation_history(
    client: TestClient, db_session: Session, monkeypatch
) -> None:
    import hashlib

    from app.core.config import AccessAccount, get_settings

    _, finding = _seed_target_and_finding(db_session)
    url = f"/api/v1/findings/{finding.id}"
    monkeypatch.setattr(
        get_settings(),
        "access_accounts",
        [
            AccessAccount(
                name="Reviewer", role="reviewer", digest=hashlib.sha256(b"fixture").hexdigest()
            ),
            AccessAccount(name="Owner", role="admin", digest=hashlib.sha256(b"owner").hexdigest()),
        ],
    )
    assert client.get(url).status_code == 401
    client.headers["Authorization"] = "Bearer invalid"
    assert client.get(url).status_code == 401
    client.headers["Authorization"] = "Bearer fixture"
    assert client.get("/api/v1/auth/session").json() == {
        "actor": "Reviewer", "role": "reviewer", "method": "token"
    }
    assert client.get(url).status_code == 200
    assert client.get("/api/v1/knowledge/documents").status_code == 403
    assert client.get("/api/v1/scans/example/evidence").status_code == 403
    assert client.post("/api/v1/reports", json={}).status_code == 403
    body = {"previous": "open", "status": "in_progress", "reason": " "}
    assert client.patch(url + "/status", json=body).status_code == 422
    body["reason"] = "Review started"
    assert client.patch(url + "/status", json=body).status_code == 200
    assert client.patch(url + "/status", json=body).status_code == 409
    body.update(previous="in_progress", status="resolved", reason="Checked fixture")
    assert client.patch(url + "/status", json=body).status_code == 200
    db_session.expunge_all()
    assert client.get(url).json()["status"] == "resolved"
    logs = client.get(url + "/history").json()
    assert len(logs) == 2
    assert logs[0]["metadata_json"] == {"previous": "in_progress", "status": "resolved"}
    assert logs[0]["actor"] == "Reviewer"
    assert [log["reason"] for log in logs] == ["Checked fixture", "Review started"]
    assert all(datetime.fromisoformat(log["created_at"]) for log in logs)
    assert client.get("/api/v1/findings/other/history").json() == []
    body.update(previous="resolved", status="open", reason="Further review")
    assert client.patch(url + "/status", json=body).status_code == 200
    db_session.expunge_all()
    assert client.get(url).json()["status"] == "open"
    assert client.get(url + "/history").json()[0]["reason"] == "Further review"
    client.headers["Authorization"] = "Bearer owner"
    assert client.get("/api/v1/auth/session").json()["role"] == "admin"
    assert client.get("/api/v1/scans/example/evidence").status_code == 200


def test_shared_mode_requires_accounts(client: TestClient, monkeypatch) -> None:
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "app_env", "production")
    monkeypatch.setattr(get_settings(), "access_accounts", [])
    assert client.get("/api/v1/findings").status_code == 403


def test_local_docker_access_is_opt_in(monkeypatch) -> None:
    from fastapi import HTTPException, Request

    from app.core.access import require_access
    from app.core.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "access_accounts", [])
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(settings, "local_docker_dashboard", False)
    route = next(r for r in app.routes if r.path == "/api/v1/findings")
    request = Request(
        {
            "type": "http",
            "method": "GET",
            "route": route,
            "path": route.path,
            "client": ("172.18.0.1", 55555),
            "server": ("localhost", 8000),
            "headers": [(b"host", b"localhost:8000"), (b"origin", b"http://127.0.0.1:5173")],
        }
    )
    with pytest.raises(HTTPException):
        require_access(request)
    monkeypatch.setattr(settings, "local_docker_dashboard", True)
    require_access(request)
    assert request.state.actor == "local-owner"
    monkeypatch.setattr(settings, "app_env", "production")
    with pytest.raises(HTTPException):
        require_access(request)


def test_compose_monitoring_only_reads_metrics(monkeypatch) -> None:
    from fastapi import HTTPException, Request

    from app.core.access import require_access
    from app.core.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "access_accounts", [])
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(settings, "local_docker_dashboard", True)

    def check(path):
        route = next(r for r in app.routes if r.path == path)
        request = Request(
            {
                "type": "http",
                "method": "GET",
                "route": route,
                "path": path,
                "client": ("172.18.0.5", 45678),
                "server": ("backend", 8000),
                "headers": [(b"host", b"backend:8000")],
            }
        )
        require_access(request)

    check("/metrics")
    with pytest.raises(HTTPException):
        check("/api/v1/findings")
    monkeypatch.setattr(settings, "app_env", "production")
    with pytest.raises(HTTPException):
        check("/metrics")


def test_legacy_pdf_download(
    client: TestClient, db_session: Session, tmp_path: Path, monkeypatch
) -> None:
    target, _ = _seed_target_and_finding(db_session)
    report = report_service.generate_target_report(db_session, target_id=target.id)
    current = report_service.resolve_report_file_path(report)
    original = current.read_bytes()
    legacy = tmp_path / "legacy"
    legacy.mkdir()
    old = current.rename(legacy / current.name)
    monkeypatch.setattr(report_service, "LEGACY_REPORTS_DIR", str(legacy))
    url = f"/api/v1/reports/{report.id}/download"
    assert client.get(url).content == original
    assert not current.exists()
    old.write_bytes(b"incorrect contents")
    assert client.get(url).status_code == 404
    current.write_bytes(original)
    assert client.get(url).content == original

def test_report_backup_restores_verified_download(
    client: TestClient, db_session: Session, tmp_path: Path, monkeypatch
):
    from zipfile import ZipFile

    target, _ = _seed_target_and_finding(db_session)
    report = report_service.generate_target_report(db_session, target_id=target.id)
    source = report_service.resolve_report_file_path(report)
    original = source.read_bytes()
    archive = tmp_path / "synthetic.zip"
    with ZipFile(archive, "x") as backup:
        backup.write(source, source.name)
    restored = tmp_path / "fresh-volume"
    restored.mkdir()
    monkeypatch.setattr(report_service, "REPORTS_DIR", restored)
    monkeypatch.setattr(report_service, "LEGACY_REPORTS_DIR", None)
    url = f"/api/v1/reports/{report.id}/download"
    assert client.get(url).status_code == 404
    with ZipFile(archive) as backup:
        (restored / source.name).write_bytes(backup.read(source.name))
    assert client.get(url).content == original
    (restored / source.name).write_bytes(b"corrupt")
    assert client.get(url).status_code == 404


def test_google_login_scope(client, monkeypatch):
    from app.core import google_login
    from app.core.config import AccessAccount, get_settings

    settings = get_settings()
    cid = "unit.apps.googleusercontent.com"
    monkeypatch.setattr(settings, "oidc_client_id", cid)
    monkeypatch.setattr(settings, "oidc_audience", cid)
    monkeypatch.setattr(settings, "app_env", "development")
    monkeypatch.setattr(settings, "access_accounts", [])
    url = "/api/v1/auth/google"
    session = "/api/v1/auth/session"
    assert client.get(session).json() == {
        "actor": "local-owner", "role": "admin", "method": "local"
    }
    assert client.get(url).json()["setup"]
    claims = {"aud": cid, "sub": "1234"}

    def verified(token, transport, audience):
        assert audience == cid
        if token == "bad.id.token":
            raise ValueError("rejected")
        return claims

    monkeypatch.setattr(google_login, "verify_oauth2_token", verified)
    client.headers["Authorization"] = "Bearer test.id.token"
    assert client.post(url + "/subject").json() == {"subject": "1234"}
    reviewer = AccessAccount(name="Test", role="reviewer", google_sub="1234")
    monkeypatch.setattr(settings, "access_accounts", [reviewer])
    settings.check_shared_access()
    assert client.post(url + "/subject").status_code == 403
    assert client.get(url).json() == {"client_id": cid, "setup": False, "manual": False}
    assert client.get("/api/v1/findings").status_code == 200
    assert client.post("/api/v1/reports", json={}).status_code == 403
    identity = client.get(session)
    assert identity.headers["cache-control"] == "no-store"
    assert identity.json() == {"actor": "Test", "role": "reviewer", "method": "google"}
    claims["sub"] = "9876"
    assert client.get(session).status_code == 401
    assert client.get("/api/v1/findings").status_code == 401
    claims.update(sub="1234", aud="another-client")
    assert client.get("/api/v1/findings").status_code == 401
    client.headers["Authorization"] = "Bearer bad.id.token"
    assert client.get("/api/v1/findings").status_code == 401
    client.headers.pop("Authorization")
    assert client.get(session).status_code == 401
    assert client.get("/api/v1/findings").status_code == 401


def test_database_and_files_restore_together(client, db_session, tmp_path):
    import hashlib
    import shutil
    import sqlite3

    from app.models.entities import Report
    from verify_restore import check_file, verify

    target, finding = _seed_target_and_finding(db_session)
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    payload = b'{"synthetic":true}'
    (evidence / "example.json").write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    record = Evidence(scan_job_id=finding.scan_job_id, storage_reference="file://.evidence/example.json",
                      sha256_hash=digest, byte_size=len(payload))
    db_session.add(record)
    db_session.flush()
    finding.evidence_id = record.id
    db_session.commit()
    report = report_service.generate_target_report(db_session, target_id=target.id)
    pdf = report_service.resolve_report_file_path(report)
    copy = tmp_path / "restored"
    copy.mkdir()
    backup_db = copy / "snapshot.sqlite"
    connection = sqlite3.connect(backup_db)
    try:
        db_session.connection().connection.driver_connection.backup(connection)
    finally:
        connection.close()
    files = shutil.copytree(report_service.REPORTS_DIR, copy / "reports")
    records = shutil.copytree(evidence, copy / "evidence")
    restored = create_engine("sqlite:///" + backup_db.as_posix())
    try:
        with Session(restored) as db:
            assert db.get(Finding, finding.id).evidence_id == record.id
            assert verify(db, files, records) == {
                Report.__tablename__: (1, 0), Evidence.__tablename__: (1, 0)
            }
            (records / "example.json").write_bytes(b"x" * len(payload))
            assert verify(db, files, records)[Evidence.__tablename__] == (1, 1)
            (files / pdf.name).unlink()
            assert verify(db, files, records)[Report.__tablename__] == (1, 1)
    finally:
        restored.dispose()
    assert not check_file(records, "file://.evidence/", "file://.evidence/../example.json", digest)
    assert pdf.exists() and (evidence / "example.json").read_bytes() == payload
