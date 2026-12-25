import hashlib

from fastapi import HTTPException, Request

from app.core.config import get_settings

REVIEW_READS = {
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


def require_access(request: Request) -> None:
    settings = get_settings()
    path = request.scope["route"].path
    if path == settings.api_v1_prefix + "/health":
        return
    if not settings.access_accounts:
        if (
            settings.app_env == "development"
            and request.client
            and request.client.host in {"127.0.0.1", "::1", "testclient"}
        ):
            request.state.actor = "local-owner"
            return
        raise HTTPException(403, "Access accounts required outside local development.")
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(401, "Enter your access token.")
    digest = hashlib.sha256(token.encode()).hexdigest()
    account = next((a for a in settings.access_accounts if a.digest == digest), None)
    if not account:
        raise HTTPException(401, "Invalid access token.")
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
