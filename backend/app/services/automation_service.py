from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import (
    AuditDecision,
    Disclosure,
    DisclosureStatus,
    DomainObservation,
    Finding,
    FindingSeverity,
    FindingStatus,
    PostureSnapshot,
    Target,
)
from app.services.authorization_service import record_audit_log


class DisclosureApprovalError(Exception):
    """Raised when attempting to send or modify a disclosure without required human approval."""


def record_domain_observation(
    db: Session,
    *,
    domain: str,
    source_name: str,
    registered_at: datetime | None = None,
    first_seen_at: datetime | None = None,
    launch_estimate: datetime | None = None,
    launch_estimate_source: str | None = None,
    launch_estimate_confidence: str | None = None,
    technology_fingerprints: list[str] | None = None,
    security_policy_url: str | None = None,
    public_security_contact: str | None = None,
) -> DomainObservation:
    """Record passive domain intelligence. NEVER authorizes or triggers active scanning."""
    normalized = domain.strip().lower().rstrip(".")
    now = datetime.now(UTC)

    existing = db.scalar(
        select(DomainObservation)
        .where(DomainObservation.domain == normalized)
        .order_by(DomainObservation.created_at.desc())
    )
    earliest_seen = (
        existing.first_seen_at
        if existing is not None
        else (first_seen_at or now)
    )

    obs = DomainObservation(
        domain=normalized,
        source_name=source_name,
        registered_at=registered_at,
        first_seen_at=earliest_seen,
        observed_at=now,
        launch_estimate=launch_estimate,
        launch_estimate_source=launch_estimate_source,
        launch_estimate_confidence=launch_estimate_confidence,
        technology_fingerprints=technology_fingerprints or [],
        security_policy_url=security_policy_url,
        public_security_contact=public_security_contact,
    )
    db.add(obs)
    db.flush()

    record_audit_log(
        db,
        actor="passive-discovery",
        action="discovery.observe",
        resource_type="domain_observation",
        resource_id=obs.id,
        decision=AuditDecision.INFO,
        reason=f"Recorded passive observation for '{normalized}' (no scan triggered).",
        metadata={"source_name": source_name, "domain": normalized},
    )
    db.commit()
    db.refresh(obs)
    return obs


def capture_posture_snapshot(db: Session, *, target_id: str) -> PostureSnapshot:
    target = db.get(Target, target_id)
    if target is None:
        raise ValueError("Target not found.")

    findings = list(db.scalars(select(Finding).where(Finding.target_id == target_id)).all())
    snapshot = PostureSnapshot(
        target_id=target_id,
        total_findings=len(findings),
        open_findings=sum(1 for f in findings if f.status == FindingStatus.OPEN),
        resolved_findings=sum(1 for f in findings if f.status == FindingStatus.RESOLVED),
        critical_count=sum(1 for f in findings if f.severity == FindingSeverity.CRITICAL),
        high_count=sum(1 for f in findings if f.severity == FindingSeverity.HIGH),
        medium_count=sum(1 for f in findings if f.severity == FindingSeverity.MEDIUM),
        low_count=sum(1 for f in findings if f.severity == FindingSeverity.LOW),
    )
    db.add(snapshot)
    db.commit()
    db.refresh(snapshot)
    return snapshot


def create_disclosure_draft(
    db: Session,
    *,
    finding_id: str,
    recipient: str,
    subject: str,
    body: str,
) -> Disclosure:
    finding = db.get(Finding, finding_id)
    if finding is None:
        raise ValueError("Finding not found.")

    disclosure = Disclosure(
        finding_id=finding.id,
        recipient=recipient,
        subject=subject,
        body=body,
        status=DisclosureStatus.DRAFT,
    )
    db.add(disclosure)
    db.flush()

    record_audit_log(
        db,
        actor="system",
        action="disclosure.draft",
        resource_type="disclosure",
        resource_id=disclosure.id,
        decision=AuditDecision.INFO,
        reason="Created disclosure draft awaiting human approval.",
        metadata={"finding_id": finding.id, "recipient": recipient},
    )
    db.commit()
    db.refresh(disclosure)
    return disclosure


def approve_disclosure(
    db: Session, *, disclosure_id: str, approved_by: str
) -> Disclosure:
    disclosure = db.get(Disclosure, disclosure_id)
    if disclosure is None:
        raise ValueError("Disclosure not found.")
    if disclosure.status != DisclosureStatus.DRAFT:
        raise DisclosureApprovalError(
            f"Only draft disclosures can be approved (current: '{disclosure.status.value}')."
        )

    disclosure.status = DisclosureStatus.APPROVED
    disclosure.approved_by = approved_by
    disclosure.approved_at = datetime.now(UTC)

    record_audit_log(
        db,
        actor=approved_by,
        action="disclosure.approve",
        resource_type="disclosure",
        resource_id=disclosure.id,
        decision=AuditDecision.ALLOW,
        reason="Human reviewer approved disclosure recipient and content.",
        metadata={"recipient": disclosure.recipient},
    )
    db.commit()
    db.refresh(disclosure)
    return disclosure


def send_disclosure(
    db: Session, *, disclosure_id: str, actor: str = "human-operator"
) -> Disclosure:
    """Record delivery ONLY after explicit human approval (no autonomous sending)."""
    disclosure = db.get(Disclosure, disclosure_id)
    if disclosure is None:
        raise ValueError("Disclosure not found.")
    if disclosure.status != DisclosureStatus.APPROVED or not disclosure.approved_by:
        record_audit_log(
            db,
            actor=actor,
            action="disclosure.send",
            resource_type="disclosure",
            resource_id=disclosure.id,
            decision=AuditDecision.DENY,
            reason="Blocked attempt to send unapproved disclosure draft.",
        )
        db.commit()
        raise DisclosureApprovalError(
            "Disclosure must be explicitly approved by a human before sending."
        )

    disclosure.status = DisclosureStatus.SENT
    disclosure.sent_at = datetime.now(UTC)
    record_audit_log(
        db,
        actor=actor,
        action="disclosure.send",
        resource_type="disclosure",
        resource_id=disclosure.id,
        decision=AuditDecision.ALLOW,
        reason="Approved disclosure marked as sent (adapter delivery boundary).",
        metadata={"recipient": disclosure.recipient, "approved_by": disclosure.approved_by},
    )
    db.commit()
    db.refresh(disclosure)
    return disclosure
