from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import (
    Disclosure,
    DomainObservation,
    PostureSnapshot,
    Report,
)
from app.schemas.automation import (
    DisclosureApprove,
    DisclosureCreate,
    DisclosureRead,
    DomainObservationCreate,
    DomainObservationRead,
    PostureSnapshotRead,
    ReportCreate,
    ReportRead,
)
from app.services.automation_service import (
    DisclosureApprovalError,
    approve_disclosure,
    capture_posture_snapshot,
    create_disclosure_draft,
    record_domain_observation,
    send_disclosure,
)
from app.services.report_service import generate_target_report, resolve_report_file_path
from app.services.scan_service import ScanPolicyError, create_scan_job

router = APIRouter(tags=["automation"])


@router.post(
    "/discovery/observations",
    response_model=DomainObservationRead,
    status_code=status.HTTP_201_CREATED,
)
def create_observation(
    payload: DomainObservationCreate, db: Annotated[Session, Depends(get_db)]
) -> DomainObservation:
    return record_domain_observation(
        db,
        domain=payload.domain,
        source_name=payload.source_name,
        registered_at=payload.registered_at,
        first_seen_at=payload.first_seen_at,
        launch_estimate=payload.launch_estimate,
        launch_estimate_source=payload.launch_estimate_source,
        launch_estimate_confidence=payload.launch_estimate_confidence,
        technology_fingerprints=payload.technology_fingerprints,
        security_policy_url=payload.security_policy_url,
        public_security_contact=payload.public_security_contact,
    )


@router.get("/discovery/observations", response_model=list[DomainObservationRead])
def list_observations(
    db: Annotated[Session, Depends(get_db)],
    domain: str | None = None,
) -> list[DomainObservation]:
    stmt = select(DomainObservation).order_by(DomainObservation.observed_at.desc())
    if domain:
        stmt = stmt.where(DomainObservation.domain == domain.strip().lower().rstrip("."))
    return list(db.scalars(stmt).all())


@router.post("/reports", response_model=ReportRead, status_code=status.HTTP_201_CREATED)
def create_report(
    payload: ReportCreate, db: Annotated[Session, Depends(get_db)]
) -> Report:
    try:
        return generate_target_report(
            db, target_id=payload.target_id, report_type=payload.report_type
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc


@router.get("/reports", response_model=list[ReportRead])
def list_reports(
    db: Annotated[Session, Depends(get_db)],
    target_id: str | None = None,
) -> list[Report]:
    stmt = select(Report).order_by(Report.created_at.desc())
    if target_id:
        stmt = stmt.where(Report.target_id == target_id)
    return list(db.scalars(stmt).all())


@router.get("/reports/{report_id}/download")
def download_report(report_id: str, db: Annotated[Session, Depends(get_db)]) -> FileResponse:
    report = db.get(Report, report_id)
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    try:
        file_path = resolve_report_file_path(report)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return FileResponse(
        path=str(file_path),
        media_type="application/pdf",
        filename=file_path.name,
    )


@router.post(
    "/disclosures",
    response_model=DisclosureRead,
    status_code=status.HTTP_201_CREATED,
)
def draft_disclosure(
    payload: DisclosureCreate, db: Annotated[Session, Depends(get_db)]
) -> Disclosure:
    try:
        return create_disclosure_draft(
            db,
            finding_id=payload.finding_id,
            recipient=str(payload.recipient),
            subject=payload.subject,
            body=payload.body,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc


@router.post("/disclosures/{disclosure_id}/approve", response_model=DisclosureRead)
def approve_disclosure_endpoint(
    disclosure_id: str,
    payload: DisclosureApprove,
    db: Annotated[Session, Depends(get_db)],
) -> Disclosure:
    try:
        return approve_disclosure(
            db, disclosure_id=disclosure_id, approved_by=payload.approved_by
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    except DisclosureApprovalError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc


@router.post("/disclosures/{disclosure_id}/send", response_model=DisclosureRead)
def send_disclosure_endpoint(
    disclosure_id: str, db: Annotated[Session, Depends(get_db)]
) -> Disclosure:
    try:
        return send_disclosure(db, disclosure_id=disclosure_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    except DisclosureApprovalError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)
        ) from exc


@router.get("/disclosures", response_model=list[DisclosureRead])
def list_disclosures(db: Annotated[Session, Depends(get_db)]) -> list[Disclosure]:
    stmt = select(Disclosure).order_by(Disclosure.created_at.desc())
    return list(db.scalars(stmt).all())


@router.post("/disclosures/{disclosure_id}/acknowledge", response_model=DisclosureRead)
def acknowledge_disclosure(
    disclosure_id: str, db: Annotated[Session, Depends(get_db)]
) -> Disclosure:
    from app.models.entities import DisclosureStatus

    disclosure = db.get(Disclosure, disclosure_id)
    if disclosure is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Disclosure not found."
        )
    if disclosure.status != DisclosureStatus.SENT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only sent disclosures can be acknowledged.",
        )
    disclosure.status = DisclosureStatus.ACKNOWLEDGED
    db.commit()
    db.refresh(disclosure)
    return disclosure


@router.post(
    "/posture/{target_id}/snapshots",
    response_model=PostureSnapshotRead,
    status_code=status.HTTP_201_CREATED,
)
def create_posture_snapshot(
    target_id: str, db: Annotated[Session, Depends(get_db)]
) -> PostureSnapshot:
    try:
        return capture_posture_snapshot(db, target_id=target_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc


@router.get("/posture/{target_id}/snapshots", response_model=list[PostureSnapshotRead])
def list_posture_snapshots(
    target_id: str, db: Annotated[Session, Depends(get_db)]
) -> list[PostureSnapshot]:
    stmt = (
        select(PostureSnapshot)
        .where(PostureSnapshot.target_id == target_id)
        .order_by(PostureSnapshot.captured_at.desc())
    )
    return list(db.scalars(stmt).all())


@router.post("/targets/{target_id}/retest", status_code=status.HTTP_201_CREATED)
def schedule_authorized_retest(
    target_id: str,
    db: Annotated[Session, Depends(get_db)],
    scanner_name: str = "zap",
    test_type: str = "zap_baseline",
    requested_url: str = "http://localhost:3000/",
) -> dict[str, str]:
    """Schedule a retest scan ONLY if target authorization remains valid."""
    try:
        job = create_scan_job(
            db,
            target_id=target_id,
            scanner_name=scanner_name,
            test_type=test_type,
            requested_url=requested_url,
            actor="retest-scheduler",
        )
    except ScanPolicyError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)
        ) from exc
    return {"scan_job_id": job.id, "status": job.status.value}
