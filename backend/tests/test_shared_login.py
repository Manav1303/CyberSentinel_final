"""Exercise the shared login configuration without a provider or real identities."""
import pytest
from fastapi.testclient import TestClient
from google.auth.exceptions import TransportError

from app import main
from app.core import access, google_login
from app.core.config import Settings

CLIENT = "synthetic.apps.googleusercontent.com"
ORIGIN = "https://dashboard.example"
SESSION = "/api/v1/auth/session"


@pytest.fixture(params=["staging", "production"])
def shared(request, monkeypatch):
    config = Settings(
        _env_file=None, app_env=request.param, cors_origins=[ORIGIN],
        access_accounts=[
            {"name": "Owner", "role": "admin", "google_sub": "1001"},
            {"name": "Editor", "role": "reviewer", "google_sub": "1002"},
        ],
        local_docker_dashboard=False, kill_switch_active=True,
        oidc_client_id=CLIENT, oidc_audience=CLIENT,
        oidc_issuer_url="https://accounts.google.com",
    )
    monkeypatch.setattr(main, "settings", config)
    monkeypatch.setattr(access, "get_settings", lambda: config)
    with TestClient(main.create_app()) as client:
        yield client


def test_shared_login_and_cors(shared):
    info = shared.get("/api/v1/auth/google")
    assert info.json() == {"client_id": CLIENT, "setup": False, "manual": False}
    assert shared.get(SESSION).status_code == 401
    assert "/api/v1/auth/google/subject" not in {r.path for r in shared.app.routes}
    assert shared.app.openapi_url is None
    for origin, expected in [(ORIGIN, 200), ("https://other.example", 400)]:
        response = shared.options(SESSION, headers={
            "Origin": origin, "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        })
        assert response.status_code == expected
        assert response.headers.get("access-control-allow-origin") == (
            origin if expected == 200 else None
        )


def test_shared_roles_and_outage(shared, monkeypatch):
    claims = {"aud": CLIENT, "sub": "1001"}

    def mock_provider(token, transport, audience):
        assert audience == CLIENT
        if not claims:
            raise TransportError("simulated outage")
        return claims

    monkeypatch.setattr(google_login, "verify_oauth2_token", mock_provider)
    shared.headers["Authorization"] = "Bearer synthetic.fixture.only"
    for subject, role in [("1001", "admin"), ("1002", "reviewer")]:
        claims["sub"] = subject
        response = shared.get(SESSION)
        assert response.status_code == 200
        assert response.json()["role"] == role
        assert response.json()["method"] == "google"
        assert response.headers["cache-control"] == "no-store"
    claims["sub"] = "1003"
    assert shared.get(SESSION).status_code == 401
    claims.clear()
    assert shared.get(SESSION).status_code == 503
