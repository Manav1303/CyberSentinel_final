import json

import pytest

from verify_release import check, shared_host


@pytest.fixture
def hosted(monkeypatch, tmp_path):
    for key, value in {
        "APP_ENV": "staging",
        "KILL_SWITCH_ACTIVE": "true",
        "LOCAL_DOCKER_DASHBOARD": "false",
        "CORS_ORIGINS": '["https://dashboard.example"]',
        "ACCESS_ACCOUNTS": json.dumps([dict(name="Test", role="admin", google_sub="1234")]),
        "OIDC_CLIENT_ID": "fixture.apps.googleusercontent.com",
        "OIDC_AUDIENCE": "fixture.apps.googleusercontent.com",
        "OIDC_ISSUER_URL": "https://accounts.google.com",
        "DATABASE_URL": "postgres://db.internal/project",
        "REDIS_URL": "rediss://cache.internal:6379",
        "REPORTS_DIR": str(tmp_path / "reports"),
        "EVIDENCE_DIR": str(tmp_path / "records"),
    }.items():
        monkeypatch.setenv(key, value)


def test_shared_preflight_does_not_write(hosted, tmp_path):
    assert check(persistent=True, google=True) == []
    assert not list(tmp_path.iterdir())


def test_expected_dashboard_among_multiple_origins(hosted, monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", '["https://first.example","https://dashboard.example"]')
    assert check(google=True, dashboard_origin="https://dashboard.example") == []


@pytest.mark.parametrize("origin", ["https://old.example", "https://dashboard.example/",
                                    "https://dashboard.example:8443", "", "https://private@example"])
def test_wrong_dashboard_fails_without_echoing_input(hosted, origin):
    errors = check(google=True, dashboard_origin=origin)
    assert errors == ["The expected dashboard origin is missing from CORS_ORIGINS."]


@pytest.mark.parametrize(("key", "value"), [
    ("APP_ENV", "development"),
    ("KILL_SWITCH_ACTIVE", "false"),
    ("LOCAL_DOCKER_DASHBOARD", "true"),
    ("CORS_ORIGINS", '["https://localhost"]'),
    ("DATABASE_URL", "sqlite:///:memory:"),
    ("REDIS_URL", "redis://127.0.0.1"),
    ("OIDC_AUDIENCE", "inconsistent"),
    ("ACCESS_ACCOUNTS", "invalid-fixture-value"),
    ("REPORTS_DIR", "relative"),
])
def test_invalid_shared_config_is_redacted(hosted, monkeypatch, key, value):
    monkeypatch.setenv(key, value)
    errors = check(persistent=True, google=True)
    assert errors
    assert "invalid-fixture-value" not in str(errors)


def test_preflight_profiles(hosted, monkeypatch):
    monkeypatch.delenv("REPORTS_DIR")
    monkeypatch.setenv("ACCESS_ACCOUNTS", json.dumps([
        dict(name="Token", role="admin", digest="a" * 64)
    ]))
    assert check() == []
    assert check(google=True)
    assert check(persistent=True)


@pytest.mark.parametrize("host", ["[::1]", "localhost.", "0.0.0.0", "cache:bad", "cache:0"])
def test_host_validation(host):
    assert not shared_host("redis://" + host, {"redis"})
