from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import Evidence, Finding, FindingSeverity, ScanJob
from app.scanners.registry import list_scanner_adapters
from app.schemas.scans import (
    EvidenceRead,
    FindingRead,
    ScanJobCreate,
    ScanJobRead,
    ScannerInfo,
)
from app.services.scan_service import (
    ScanPolicyError,
    cancel_scan_job,
    create_scan_job,
    execute_scan_job,
)

router = APIRouter(tags=["scans"])


@router.get("/scanners", response_model=list[ScannerInfo])
def get_scanners() -> list[ScannerInfo]:
    return [
        ScannerInfo(
            name=adapter.name,
            supported_test_types=list(adapter.supported_test_types),
            available=adapter.is_available(),
            default_timeout_seconds=adapter.default_timeout_seconds,
        )
        for adapter in list_scanner_adapters()
    ]


@router.post("/scans", response_model=ScanJobRead, status_code=status.HTTP_201_CREATED)
def create_scan(
    payload: ScanJobCreate, db: Annotated[Session, Depends(get_db)]
) -> ScanJob:
    try:
        return create_scan_job(
            db,
            target_id=payload.target_id,
            scanner_name=payload.scanner_name,
            test_type=payload.test_type,
            requested_url=payload.requested_url,
            profile=payload.profile,
            timeout_seconds=payload.timeout_seconds,
        )
    except ScanPolicyError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@router.get("/scans", response_model=list[ScanJobRead])
def list_scans(
    db: Annotated[Session, Depends(get_db)],
    target_id: str | None = None,
) -> list[ScanJob]:
    stmt = select(ScanJob).order_by(ScanJob.created_at.desc())
    if target_id:
        stmt = stmt.where(ScanJob.target_id == target_id)
    return list(db.scalars(stmt).all())


@router.get("/scans/{scan_job_id}", response_model=ScanJobRead)
def get_scan(scan_job_id: str, db: Annotated[Session, Depends(get_db)]) -> ScanJob:
    job = db.get(ScanJob, scan_job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan job not found.")
    return job


@router.post("/scans/{scan_job_id}/execute", response_model=ScanJobRead)
def execute_scan(scan_job_id: str, db: Annotated[Session, Depends(get_db)]) -> ScanJob:
    try:
        return execute_scan_job(db, scan_job_id=scan_job_id)
    except ScanPolicyError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.post("/scans/{scan_job_id}/cancel", response_model=ScanJobRead)
def cancel_scan(scan_job_id: str, db: Annotated[Session, Depends(get_db)]) -> ScanJob:
    try:
        return cancel_scan_job(db, scan_job_id=scan_job_id)
    except ScanPolicyError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get("/scans/{scan_job_id}/evidence", response_model=list[EvidenceRead])
def list_scan_evidence(
    scan_job_id: str, db: Annotated[Session, Depends(get_db)]
) -> list[Evidence]:
    stmt = select(Evidence).where(Evidence.scan_job_id == scan_job_id)
    return list(db.scalars(stmt).all())


@router.get("/findings", response_model=list[FindingRead])
def list_findings(
    db: Annotated[Session, Depends(get_db)],
    target_id: str | None = None,
    scan_job_id: str | None = None,
    severity: FindingSeverity | None = None,
) -> list[Finding]:
    stmt = select(Finding).order_by(Finding.created_at.desc())
    if target_id:
        stmt = stmt.where(Finding.target_id == target_id)
    if scan_job_id:
        stmt = stmt.where(Finding.scan_job_id == scan_job_id)
    if severity:
        stmt = stmt.where(Finding.severity == severity)
    return list(db.scalars(stmt).all())


@router.get("/findings/{finding_id}", response_model=FindingRead)
def get_finding(finding_id: str, db: Annotated[Session, Depends(get_db)]) -> Finding:
    finding = db.get(Finding, finding_id)
    if finding is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found.")
    return finding
