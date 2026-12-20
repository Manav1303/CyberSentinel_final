from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import (
    AuditDecision,
    AuditLog,
    Authorization,
    AuthorizationStatus,
    ScopeRule,
    Target,
    TargetStatus,
)
from app.services.target_safety import (
    TargetSafetyError,
    canonicalize_target_url,
    validate_destination_safety,
)


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


@dataclass(frozen=True)
class AuthorizationDecision:
    allowed: bool
    reason: str
    target_id: str
    authorization_id: str | None = None
    max_requests_per_minute: int | None = None
    max_concurrency: int | None = None


def record_audit_log(
    db: Session,
    *,
    actor: str,
    action: str,
    resource_type: str,
    resource_id: str,
    decision: AuditDecision,
    reason: str,
    metadata: dict[str, object] | None = None,
) -> AuditLog:
    entry = AuditLog(
        actor=actor,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        decision=decision,
        reason=reason,
        metadata_json=metadata or {},
    )
    db.add(entry)
    db.flush()
    return entry


def _host_matches(hostname: str, allowed_hosts: list[str]) -> bool:
    normalized = hostname.lower().rstrip(".")
    for pattern in allowed_hosts:
        p = pattern.lower().strip().rstrip(".")
        if not p:
            continue
        if p.startswith("*."):
            suffix = p[2:]
            if normalized == suffix or normalized.endswith(f".{suffix}"):
                return True
        elif normalized == p:
            return True
    return False


def _path_matches(path: str, prefixes: list[str]) -> bool:
    return any(path.startswith(prefix) for prefix in prefixes if prefix)


def evaluate_assessment_authorization(
    db: Session,
    *,
    target_id: str,
    requested_url: str,
    test_type: str,
    actor: str = "system",
    resolve_dns: bool = True,
) -> AuthorizationDecision:
    """Server-side deny-by-default authorization and scope check."""
    now = datetime.now(UTC)

    def deny(
        reason: str,
        *,
        authorization_id: str | None = None,
        metadata: dict[str, object] | None = None,
    ) -> AuthorizationDecision:
        record_audit_log(
            db,
            actor=actor,
            action="authorization.check",
            resource_type="target",
            resource_id=target_id,
            decision=AuditDecision.DENY,
            reason=reason,
            metadata={
                "requested_url": requested_url,
                "test_type": test_type,
                "authorization_id": authorization_id,
                **(metadata or {}),
            },
        )
        db.commit()
        return AuthorizationDecision(
            allowed=False,
            reason=reason,
            target_id=target_id,
            authorization_id=authorization_id,
        )

    target = db.get(Target, target_id)
    if target is None:
        return deny("Target not found.")

    if target.status != TargetStatus.AUTHORIZED:
        return deny(f"Target status '{target.status.value}' does not permit active testing.")

    stmt = (
        select(Authorization)
        .where(Authorization.target_id == target.id)
        .order_by(Authorization.created_at.desc())
    )
    authorizations = list(db.scalars(stmt).all())
    if not authorizations:
        return deny("No authorization record found for target.")

    active_auth: Authorization | None = None
    for auth in authorizations:
        if auth.status == AuthorizationStatus.ACTIVE:
            active_auth = auth
            break

    if active_auth is None:
        latest_status = authorizations[0].status.value
        return deny(
            f"No active authorization available (latest status: '{latest_status}').",
            authorization_id=authorizations[0].id,
        )

    if not active_auth.verified_by.strip() or not active_auth.evidence_reference.strip():
        return deny(
            "Authorization is missing verifier or evidence reference.",
            authorization_id=active_auth.id,
        )

    if _as_utc(active_auth.valid_from) > now:
        return deny(
            "Authorization is not yet valid.",
            authorization_id=active_auth.id,
        )

    if _as_utc(active_auth.expires_at) <= now:
        active_auth.status = AuthorizationStatus.EXPIRED
        target.status = TargetStatus.EXPIRED
        return deny(
            "Authorization has expired.",
            authorization_id=active_auth.id,
        )

    try:
        canonical = canonicalize_target_url(requested_url)
        validate_destination_safety(requested_url, target.mode, resolve_dns=resolve_dns)
    except TargetSafetyError as exc:
        return deny(
            f"Destination failed safety/SSRF validation: {exc}",
            authorization_id=active_auth.id,
        )

    scope_stmt = select(ScopeRule).where(ScopeRule.authorization_id == active_auth.id)
    scope_rules = list(db.scalars(scope_stmt).all())
    if not scope_rules:
        return deny(
            "No scope rules defined for authorization.",
            authorization_id=active_auth.id,
        )

    matched_scope: ScopeRule | None = None
    rejection_reasons: list[str] = []

    for rule in scope_rules:
        if _as_utc(rule.expires_at) <= now:
            rejection_reasons.append("scope rule expired")
            continue
        if not _host_matches(canonical.hostname, rule.allowed_hosts):
            rejection_reasons.append(f"host '{canonical.hostname}' out of scope")
            continue
        if rule.excluded_paths and _path_matches(canonical.path, rule.excluded_paths):
            rejection_reasons.append(f"path '{canonical.path}' is explicitly excluded")
            continue
        if rule.allowed_paths and not _path_matches(canonical.path, rule.allowed_paths):
            rejection_reasons.append(f"path '{canonical.path}' not in allowed_paths")
            continue
        allowed_types = {t.lower() for t in rule.allowed_test_types}
        if test_type.lower() not in allowed_types:
            rejection_reasons.append(f"test type '{test_type}' not permitted")
            continue
        matched_scope = rule
        break

    if matched_scope is None:
        detail = "; ".join(dict.fromkeys(rejection_reasons)) or "request out of scope"
        return deny(
            f"Scope check failed: {detail}.",
            authorization_id=active_auth.id,
        )

    record_audit_log(
        db,
        actor=actor,
        action="authorization.check",
        resource_type="target",
        resource_id=target.id,
        decision=AuditDecision.ALLOW,
        reason="Authorization, scope, and destination safety checks passed.",
        metadata={
            "requested_url": canonical.canonical_url,
            "test_type": test_type,
            "authorization_id": active_auth.id,
            "scope_rule_id": matched_scope.id,
        },
    )
    db.commit()
    return AuthorizationDecision(
        allowed=True,
        reason="Authorized within valid scope.",
        target_id=target.id,
        authorization_id=active_auth.id,
        max_requests_per_minute=matched_scope.max_requests_per_minute,
        max_concurrency=matched_scope.max_concurrency,
    )
