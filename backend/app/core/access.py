import hashlib
from ipaddress import ip_address

from fastapi import HTTPException, Request

from app.core.config import get_settings

REVIEW_READS = {
    "/auth/session",
    "/targets",
    "/targets/{target_id}",
    "/scanners",
    "/scans",
    "/findings",
    "/findings/{finding_id}",
    "/findings/{finding_id}/history",
    "/reports",
    "/reports/{report_id}/download",
    "/disclosures",
    "/audit-logs",
    "/agents/runs",
    "/authorizations",
    "/catalog/tests",
}


def _local_dashboard(request: Request) -> bool:
    # Docker Desktop forwards loopback connections through its internal network.
    # Only opt in on a trusted bridge with the API published on 127.0.0.1.
    metrics = (
        request.scope["route"].path == "/metrics"
        and request.method == "GET"
        and request.url.hostname == "backend"
        and "origin" not in request.headers
    )
    if not metrics and request.url.hostname not in {"localhost", "127.0.0.1", "::1"}:
        return False
    origin = request.headers.get("origin")
    if origin and origin not in {"http://localhost:5173", "http://127.0.0.1:5173"}:
        return False
    if not request.client:
        return False
    try:
        peer = ip_address(request.client.host)
    except ValueError:
        return False
    return peer.is_private and not peer.is_unspecified


def require_access(request: Request) -> None:
    settings = get_settings()
    path = request.scope["route"].path
    if path in {settings.api_v1_prefix + "/health", settings.api_v1_prefix + "/auth/google"}:
        return
    if not settings.access_accounts:
        if (
            settings.app_env == "development"
            and request.client
            and (
                request.client.host == "testclient"
                or (settings.local_docker_dashboard and _local_dashboard(request))
                or (
                    not settings.local_docker_dashboard
                    and request.client.host in {"127.0.0.1", "::1"}
                )
            )
        ):
            request.state.role = "admin"
            request.state.method = "local"
            request.state.actor = "local-owner"
            return
        raise HTTPException(403, "Access accounts required outside local development.")
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(401, "Enter your access token.")
    digest = hashlib.sha256(token.encode()).hexdigest()
    account = next((a for a in settings.access_accounts if a.digest == digest), None)
    if not account and any(a.google_sub for a in settings.access_accounts):
        from app.core.google_login import verify_subject

        subject = verify_subject(token, settings.oidc_client_id)
        account = next((a for a in settings.access_accounts if a.google_sub == subject), None)
    if not account:
        raise HTTPException(401, "Invalid or unapproved sign-in.")
    request.state.role = account.role
    request.state.method = "google" if account.google_sub else "token"
    request.state.actor = account.name
    if account.role == "admin":
        return
    if request.method == "GET" and path.removeprefix(settings.api_v1_prefix) in REVIEW_READS:
        return
    if (
        request.method == "PATCH"
        and path == settings.api_v1_prefix + "/findings/{finding_id}/status"
    ):
        return
    raise HTTPException(403, "Administrator access required.")
