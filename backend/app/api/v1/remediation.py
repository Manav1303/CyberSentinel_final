from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import AuditDecision, AuditLog, Finding, FindingStatus
from app.schemas.authorizations import AuditLogRead
from app.schemas.scans import FindingRead
from app.services.authorization_service import record_audit_log

router = APIRouter(prefix="/findings", tags=["remediation"])


class StatusChange(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    previous: FindingStatus
    status: FindingStatus
    reason: str = Field(min_length=1, max_length=500)


@router.patch("/{finding_id}/status", response_model=FindingRead)
def change_status(
    finding_id: str,
    payload: StatusChange,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> Finding:
    if payload.previous == payload.status:
        raise HTTPException(422, "Choose a different status.")
    finding = db.scalar(
        update(Finding)
        .where(Finding.id == finding_id, Finding.status == payload.previous)
        .values(status=payload.status)
        .returning(Finding)
    )
    if finding is None:
        if db.get(Finding, finding_id) is None:
            raise HTTPException(404, "Finding not found.")
        raise HTTPException(409, "Status has changed. Refresh and review the latest finding.")
    record_audit_log(
        db,
        actor=request.state.actor,
        action="finding.status",
        resource_type="finding",
        resource_id=finding_id,
        decision=AuditDecision.INFO,
        reason=payload.reason,
        metadata={"previous": payload.previous.value, "status": payload.status.value},
    )
    db.commit()
    db.refresh(finding)
    return finding


@router.get("/{finding_id}/history", response_model=list[AuditLogRead])
def history(finding_id: str, db: Annotated[Session, Depends(get_db)]) -> list[AuditLog]:
    return list(
        db.scalars(
            select(AuditLog)
            .where(
                AuditLog.resource_id == finding_id,
                AuditLog.action == "finding.status",
            )
            .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        )
    )
