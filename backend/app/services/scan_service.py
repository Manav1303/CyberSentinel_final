import hashlib
import os
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.entities import (
    AuditDecision,
    Evidence,
    Finding,
    ScanJob,
    ScanJobStatus,
)
from app.scanners.base import ScannerExecutionError
from app.scanners.registry import get_scanner_adapter
from app.services.authorization_service import (
    evaluate_assessment_authorization,
    record_audit_log,
)

EVIDENCE_DIR = Path(os.getenv("EVIDENCE_DIR") or Path(__file__).resolve().parents[3] / ".evidence")


class ScanPolicyError(Exception):
    """Raised when a scan job violates authorization, scope, or state constraints."""


def _store_raw_evidence(scan_job_id: str, raw_output: str) -> tuple[str, str, int]:
    """Persist immutable raw scanner output and return (storage_ref, sha256_hex, byte_size)."""
    if "/" in scan_job_id or "\\" in scan_job_id or ".." in scan_job_id:
        raise ScanPolicyError("Invalid scan job identifier for evidence storage.")
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    raw_bytes = raw_output.encode("utf-8")
    digest = hashlib.sha256(raw_bytes).hexdigest()
    filename = f"{scan_job_id}_{digest[:12]}.json"
    file_path = (EVIDENCE_DIR / filename).resolve()
    if not file_path.is_relative_to(EVIDENCE_DIR.resolve()):
        raise ScanPolicyError("Evidence path resolved outside protected storage directory.")
    file_path.write_bytes(raw_bytes)
    return f"file://.evidence/{filename}", digest, len(raw_bytes)


def create_scan_job(
    db: Session,
    *,
    target_id: str,
    scanner_name: str,
    test_type: str,
    requested_url: str,
    profile: str = "baseline",
    timeout_seconds: int = 300,
    actor: str = "api-user",
) -> ScanJob:
    adapter = get_scanner_adapter(scanner_name)
    if adapter is None:
        raise ScanPolicyError(f"Unknown scanner '{scanner_name}'.")

    if test_type.lower() not in {t.lower() for t in adapter.supported_test_types}:
        raise ScanPolicyError(
            f"Scanner '{scanner_name}' does not support test type '{test_type}'."
        )

    # Gate 1: server-side authorization and scope check at job creation
    decision = evaluate_assessment_authorization(
        db,
        target_id=target_id,
        requested_url=requested_url,
        test_type=test_type,
        actor=actor,
    )
    if not decision.allowed:
        raise ScanPolicyError(f"Authorization denied: {decision.reason}")

    job = ScanJob(
        target_id=target_id,
        authorization_id=decision.authorization_id,
        scanner_name=adapter.name,
        test_type=test_type,
        profile=profile,
        requested_url=requested_url,
        status=ScanJobStatus.QUEUED,
        timeout_seconds=timeout_seconds,
    )
    db.add(job)
    db.flush()

    record_audit_log(
        db,
        actor=actor,
        action="scan.create",
        resource_type="scan_job",
        resource_id=job.id,
        decision=AuditDecision.ALLOW,
        reason=f"Queued '{adapter.name}' scan job under authorization.",
        metadata={"target_id": target_id, "authorization_id": decision.authorization_id},
    )
    db.commit()
    db.refresh(job)
    return job


def execute_scan_job(
    db: Session,
    *,
    scan_job_id: str,
    actor: str = "worker",
) -> ScanJob:
    job = db.get(ScanJob, scan_job_id)
    if job is None:
        raise ScanPolicyError("Scan job not found.")

    if job.status in {
        ScanJobStatus.CANCELLED,
        ScanJobStatus.COMPLETED,
        ScanJobStatus.RUNNING,
    }:
        raise ScanPolicyError(
            f"Cannot execute scan job in state '{job.status.value}'."
        )

    adapter = get_scanner_adapter(job.scanner_name)
    if adapter is None:
        job.status = ScanJobStatus.FAILED
        job.error_message = f"Scanner adapter '{job.scanner_name}' not found."
        db.commit()
        db.refresh(job)
        return job

    # Global emergency kill switch (Section G required control)
    from app.core.config import get_settings

    if get_settings().kill_switch_active:
        job.status = ScanJobStatus.BLOCKED
        job.error_message = "Global kill switch is active; all scan execution halted."
        job.completed_at = datetime.now(UTC)
        record_audit_log(
            db,
            actor=actor,
            action="scan.execute",
            resource_type="scan_job",
            resource_id=job.id,
            decision=AuditDecision.DENY,
            reason=job.error_message,
        )
        db.commit()
        db.refresh(job)
        return job

    # Gate 2: mandatory re-validation immediately before launching any scanner
    decision = evaluate_assessment_authorization(
        db,
        target_id=job.target_id,
        requested_url=job.requested_url,
        test_type=job.test_type,
        actor=actor,
    )
    if not decision.allowed:
        job.status = ScanJobStatus.BLOCKED
        job.error_message = f"Blocked at execution time: {decision.reason}"
        job.completed_at = datetime.now(UTC)
        record_audit_log(
            db,
            actor=actor,
            action="scan.execute",
            resource_type="scan_job",
            resource_id=job.id,
            decision=AuditDecision.DENY,
            reason=job.error_message,
            metadata={"target_id": job.target_id},
        )
        db.commit()
        db.refresh(job)
        return job

    job.status = ScanJobStatus.RUNNING
    job.started_at = datetime.now(UTC)
    job.error_message = None
    db.commit()

    try:
        result = adapter.execute(
            job.requested_url,
            job.profile,
            timeout_seconds=job.timeout_seconds,
            max_requests_per_minute=decision.max_requests_per_minute or 30,
        )
    except ScannerExecutionError as exc:
        job.status = ScanJobStatus.FAILED
        job.error_message = str(exc)
        job.completed_at = datetime.now(UTC)
        record_audit_log(
            db,
            actor=actor,
            action="scan.execute",
            resource_type="scan_job",
            resource_id=job.id,
            decision=AuditDecision.INFO,
            reason=f"Scanner execution failed: {exc}",
            metadata={"scanner_name": job.scanner_name},
        )
        db.commit()
        db.refresh(job)
        return job

    storage_ref, sha256_hash, byte_size = _store_raw_evidence(job.id, result.raw_output)
    evidence = Evidence(
        scan_job_id=job.id,
        storage_reference=storage_ref,
        sha256_hash=sha256_hash,
        content_type="application/json",
        byte_size=byte_size,
    )
    db.add(evidence)
    db.flush()

    for normalized in result.findings:
        db.add(
            Finding(
                scan_job_id=job.id,
                target_id=job.target_id,
                evidence_id=evidence.id,
                scanner_name=normalized.scanner_name,
                rule_id=normalized.rule_id,
                title=normalized.title,
                description=normalized.description,
                severity=normalized.severity,
                confidence=normalized.confidence,
                cwe_id=normalized.cwe_id,
                cve_id=normalized.cve_id,
                location=normalized.location,
                remediation_hint=normalized.remediation_hint,
            )
        )

    job.scanner_version = result.scanner_version
    job.status = ScanJobStatus.COMPLETED
    job.completed_at = datetime.now(UTC)

    record_audit_log(
        db,
        actor=actor,
        action="scan.execute",
        resource_type="scan_job",
        resource_id=job.id,
        decision=AuditDecision.ALLOW,
        reason=f"Scan completed with {len(result.findings)} normalized findings.",
        metadata={
            "scanner_name": job.scanner_name,
            "evidence_id": evidence.id,
            "sha256_hash": sha256_hash,
            "finding_count": len(result.findings),
        },
    )
    db.commit()
    db.refresh(job)
    return job


def cancel_scan_job(db: Session, *, scan_job_id: str, actor: str = "api-user") -> ScanJob:
    job = db.get(ScanJob, scan_job_id)
    if job is None:
        raise ScanPolicyError("Scan job not found.")

    if job.status in {ScanJobStatus.COMPLETED, ScanJobStatus.FAILED, ScanJobStatus.BLOCKED}:
        raise ScanPolicyError(f"Cannot cancel scan job in state '{job.status.value}'.")

    job.status = ScanJobStatus.CANCELLED
    job.completed_at = datetime.now(UTC)
    job.error_message = "Cancelled by user."
    record_audit_log(
        db,
        actor=actor,
        action="scan.cancel",
        resource_type="scan_job",
        resource_id=job.id,
        decision=AuditDecision.INFO,
        reason="Scan job cancelled.",
    )
    db.commit()
    db.refresh(job)
    return job
