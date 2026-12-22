from collections.abc import Generator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.session import Base, get_db
from app.main import app
from app.services import target_safety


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
    db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    # Deterministic DNS resolution for public test domains without external network calls
    def fake_resolve(hostname: str) -> list[str]:
        if hostname == "rebind.example.com":
            return ["192.168.1.50"]
        return ["93.184.216.34"]

    monkeypatch.setattr(target_safety, "resolve_hostname_ips", fake_resolve)
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def _create_authorized_target(client: TestClient) -> dict:
    resp = client.post(
        "/api/v1/targets",
        json={
            "url": "https://app.example.com",
            "owner_name": "Alice",
            "organization_name": "Example Org",
            "contact_email": "security@example.com",
            "mode": "authorized",
        },
    )
    assert resp.status_code == 201
    return resp.json()


def _grant_authorization(
    client: TestClient,
    target_id: str,
    *,
    valid_from: datetime,
    expires_at: datetime,
) -> dict:
    resp = client.post(
        "/api/v1/authorizations",
        json={
            "target_id": target_id,
            "evidence_reference": "s3://evidence/signed-roe-2026.pdf",
            "authority_notes": "Signed RoE from CISO",
            "verified_by": "sec-lead@cybersentinel.local",
            "valid_from": valid_from.isoformat(),
            "expires_at": expires_at.isoformat(),
            "scope_rules": [
                {
                    "allowed_hosts": ["app.example.com"],
                    "allowed_paths": ["/"],
                    "excluded_paths": ["/admin", "/billing"],
                    "allowed_test_types": ["web_passive", "zap_baseline"],
                    "max_requests_per_minute": 30,
                    "max_concurrency": 2,
                    "expires_at": expires_at.isoformat(),
                }
            ],
        },
    )
    assert resp.status_code == 201
    return resp.json()


def test_target_defaults_to_passive_only_and_denies_active_check(client: TestClient) -> None:
    target = _create_authorized_target(client)
    assert target["status"] == "passive_only"

    check = client.post(
        "/api/v1/authorizations/check",
        json={
            "target_id": target["id"],
            "requested_url": "https://app.example.com/login",
            "test_type": "zap_baseline",
        },
    )
    assert check.status_code == 200
    body = check.json()
    assert body["allowed"] is False
    assert "passive_only" in body["reason"]


@pytest.mark.parametrize(
    "blocked_url",
    [
        "http://127.0.0.1:8000",
        "http://169.254.169.254/latest/meta-data",
        "http://10.0.0.5/internal",
        "https://rebind.example.com/",
        "ftp://app.example.com/file",
    ],
)
def test_ssrf_and_prohibited_destinations_blocked_in_authorized_mode(
    client: TestClient, blocked_url: str
) -> None:
    resp = client.post(
        "/api/v1/targets",
        json={
            "url": blocked_url,
            "owner_name": "Alice",
            "organization_name": "Example Org",
            "mode": "authorized",
        },
    )
    assert resp.status_code == 400


def test_lab_mode_allowlist_permits_juice_shop_and_blocks_external(client: TestClient) -> None:
    bad_lab = client.post(
        "/api/v1/targets",
        json={
            "url": "https://app.example.com",
            "owner_name": "Lab Owner",
            "organization_name": "Internal Lab",
            "mode": "lab",
        },
    )
    assert bad_lab.status_code == 400

    good_lab = client.post(
        "/api/v1/targets",
        json={
            "url": "http://localhost:3000",
            "owner_name": "Lab Owner",
            "organization_name": "Internal Lab",
            "mode": "lab",
        },
    )
    assert good_lab.status_code == 201
    assert good_lab.json()["mode"] == "lab"


def test_valid_authorization_allows_in_scope_and_denies_out_of_scope(client: TestClient) -> None:
    target = _create_authorized_target(client)
    now = datetime.now(UTC)
    _grant_authorization(
        client,
        target["id"],
        valid_from=now - timedelta(hours=1),
        expires_at=now + timedelta(days=7),
    )

    allowed = client.post(
        "/api/v1/authorizations/check",
        json={
            "target_id": target["id"],
            "requested_url": "https://app.example.com/api/v1/items",
            "test_type": "zap_baseline",
        },
    )
    assert allowed.status_code == 200
    assert allowed.json()["allowed"] is True
    assert allowed.json()["max_requests_per_minute"] == 30

    excluded = client.post(
        "/api/v1/authorizations/check",
        json={
            "target_id": target["id"],
            "requested_url": "https://app.example.com/admin/users",
            "test_type": "zap_baseline",
        },
    )
    assert excluded.json()["allowed"] is False
    assert "excluded" in excluded.json()["reason"]

    wrong_host = client.post(
        "/api/v1/authorizations/check",
        json={
            "target_id": target["id"],
            "requested_url": "https://other.example.com/",
            "test_type": "zap_baseline",
        },
    )
    assert wrong_host.json()["allowed"] is False

    wrong_type = client.post(
        "/api/v1/authorizations/check",
        json={
            "target_id": target["id"],
            "requested_url": "https://app.example.com/",
            "test_type": "bruteforce",
        },
    )
    assert wrong_type.json()["allowed"] is False


def test_expired_and_revoked_authorizations_denied_and_audited(client: TestClient) -> None:
    target = _create_authorized_target(client)
    now = datetime.now(UTC)

    # Expired authorization
    _grant_authorization(
        client,
        target["id"],
        valid_from=now - timedelta(days=2),
        expires_at=now - timedelta(minutes=5),
    )
    expired_check = client.post(
        "/api/v1/authorizations/check",
        json={
            "target_id": target["id"],
            "requested_url": "https://app.example.com/",
            "test_type": "zap_baseline",
        },
    )
    assert expired_check.json()["allowed"] is False

    # Active authorization, then revoked
    auth = _grant_authorization(
        client,
        target["id"],
        valid_from=now - timedelta(hours=1),
        expires_at=now + timedelta(days=1),
    )
    revoke = client.post(f"/api/v1/authorizations/{auth['id']}/revoke")
    assert revoke.status_code == 200
    assert revoke.json()["status"] == "revoked"

    revoked_check = client.post(
        "/api/v1/authorizations/check",
        json={
            "target_id": target["id"],
            "requested_url": "https://app.example.com/",
            "test_type": "zap_baseline",
        },
    )
    assert revoked_check.json()["allowed"] is False
    assert "revoked" in revoked_check.json()["reason"]

    logs = client.get("/api/v1/audit-logs")
    assert logs.status_code == 200
    actions = [entry["action"] for entry in logs.json()]
    assert "target.create" in actions
    assert "authorization.create" in actions
    assert "authorization.revoke" in actions
    assert "authorization.check" in actions


def test_target_update_delete_and_scope_expiry_validation(client: TestClient) -> None:
    target = _create_authorized_target(client)

    # Cannot bypass authorization gateway via PATCH status=authorized
    bypass = client.patch(
        f"/api/v1/targets/{target['id']}",
        json={"status": "authorized"},
    )
    assert bypass.status_code == 400

    # Allowed metadata update
    updated = client.patch(
        f"/api/v1/targets/{target['id']}",
        json={"owner_name": "Bob", "status": "authorization_pending"},
    )
    assert updated.status_code == 200
    assert updated.json()["owner_name"] == "Bob"
    assert updated.json()["status"] == "authorization_pending"

    # Scope rule cannot outlive parent authorization
    now = datetime.now(UTC)
    bad_scope = client.post(
        "/api/v1/authorizations",
        json={
            "target_id": target["id"],
            "evidence_reference": "s3://evidence/roe.pdf",
            "verified_by": "sec-lead@cybersentinel.local",
            "valid_from": now.isoformat(),
            "expires_at": (now + timedelta(days=1)).isoformat(),
            "scope_rules": [
                {
                    "allowed_hosts": ["app.example.com"],
                    "allowed_paths": ["/"],
                    "excluded_paths": [],
                    "allowed_test_types": ["zap_baseline"],
                    "expires_at": (now + timedelta(days=5)).isoformat(),
                }
            ],
        },
    )
    assert bad_scope.status_code == 400

    # List authorizations works
    auth_list = client.get(f"/api/v1/authorizations?target_id={target['id']}")
    assert auth_list.status_code == 200
    assert auth_list.json() == []

    # Audited delete works
    deleted = client.delete(f"/api/v1/targets/{target['id']}")
    assert deleted.status_code == 204
    assert client.get(f"/api/v1/targets/{target['id']}").status_code == 404


def test_redirect_destination_validation(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.models.entities import OperatingMode

    monkeypatch.setattr(target_safety, "resolve_hostname_ips", lambda _: ["93.184.216.34"])

    ok = target_safety.validate_redirect_destination(
        "https://app.example.com/callback",
        OperatingMode.AUTHORIZED,
        ["app.example.com"],
    )
    assert ok.hostname == "app.example.com"

    with pytest.raises(target_safety.TargetSafetyError):
        target_safety.validate_redirect_destination(
            "https://evil.example.com/steal",
            OperatingMode.AUTHORIZED,
            ["app.example.com"],
        )

    with pytest.raises(target_safety.TargetSafetyError):
        target_safety.validate_redirect_destination(
            "http://169.254.169.254/latest/meta-data",
            OperatingMode.AUTHORIZED,
            ["169.254.169.254"],
        )


def test_permission_request_draft_keeps_target_passive_only(client: TestClient) -> None:
    target = _create_authorized_target(client)
    resp = client.post(f"/api/v1/targets/{target['id']}/permission-request-draft")
    assert resp.status_code == 200
    body = resp.json()
    assert body["recipient"] == "security@example.com"
    assert "explicit written permission" in body["body"]

    refreshed = client.get(f"/api/v1/targets/{target['id']}").json()
    assert refreshed["status"] == "passive_only"
