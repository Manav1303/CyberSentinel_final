from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import AuditDecision, Target, TargetStatus
from app.schemas.targets import TargetCreate, TargetRead, TargetUpdate
from app.services.authorization_service import record_audit_log
from app.services.target_safety import TargetSafetyError, validate_destination_safety

router = APIRouter(prefix="/targets", tags=["targets"])


@router.post("", response_model=TargetRead, status_code=status.HTTP_201_CREATED)
def create_target(
    payload: TargetCreate, db: Annotated[Session, Depends(get_db)]
) -> Target:
    try:
        canonical = validate_destination_safety(payload.url, payload.mode, resolve_dns=True)
    except TargetSafetyError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    existing = db.scalar(select(Target).where(Target.canonical_url == canonical.canonical_url))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Target with this canonical URL already exists.",
        )

    target = Target(
        canonical_url=canonical.canonical_url,
        hostname=canonical.hostname,
        owner_name=payload.owner_name,
        organization_name=payload.organization_name,
        contact_email=str(payload.contact_email) if payload.contact_email else None,
        mode=payload.mode,
        status=TargetStatus.PASSIVE_ONLY,
    )
    db.add(target)
    db.flush()

    record_audit_log(
        db,
        actor=payload.owner_name,
        action="target.create",
        resource_type="target",
        resource_id=target.id,
        decision=AuditDecision.INFO,
        reason=f"Registered target in '{payload.mode.value}' mode as passive_only.",
        metadata={"canonical_url": target.canonical_url, "mode": target.mode.value},
    )
    db.commit()
    db.refresh(target)
    return target


@router.get("", response_model=list[TargetRead])
def list_targets(db: Annotated[Session, Depends(get_db)]) -> list[Target]:
    stmt = select(Target).order_by(Target.created_at.desc())
    return list(db.scalars(stmt).all())


@router.get("/{target_id}", response_model=TargetRead)
def get_target(target_id: str, db: Annotated[Session, Depends(get_db)]) -> Target:
    target = db.get(Target, target_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target not found.")
    return target


@router.patch("/{target_id}", response_model=TargetRead)
def update_target(
    target_id: str, payload: TargetUpdate, db: Annotated[Session, Depends(get_db)]
) -> Target:
    target = db.get(Target, target_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target not found.")

    if payload.status == TargetStatus.AUTHORIZED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Targets cannot be marked authorized directly; create an authorization record.",
        )

    updates = payload.model_dump(exclude_unset=True)
    if "contact_email" in updates and updates["contact_email"] is not None:
        updates["contact_email"] = str(updates["contact_email"])
    for field, value in updates.items():
        setattr(target, field, value)

    record_audit_log(
        db,
        actor=target.owner_name,
        action="target.update",
        resource_type="target",
        resource_id=target.id,
        decision=AuditDecision.INFO,
        reason="Updated target metadata.",
        metadata={"updated_fields": sorted(updates.keys())},
    )
    db.commit()
    db.refresh(target)
    return target


@router.delete("/{target_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_target(target_id: str, db: Annotated[Session, Depends(get_db)]) -> None:
    target = db.get(Target, target_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target not found.")

    canonical_url = target.canonical_url
    actor = target.owner_name
    db.delete(target)
    record_audit_log(
        db,
        actor=actor,
        action="target.delete",
        resource_type="target",
        resource_id=target_id,
        decision=AuditDecision.INFO,
        reason="Deleted target and cascaded dependent records.",
        metadata={"canonical_url": canonical_url},
    )
    db.commit()


@router.post("/{target_id}/permission-request-draft")
def create_permission_request_draft(
    target_id: str, db: Annotated[Session, Depends(get_db)]
) -> dict[str, str]:
    """Generate a draft outreach message asking a target owner for written permission.

    Draft-only: never sends outbound emails and never grants scan authorization.
    """
    target = db.get(Target, target_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target not found.")

    recipient = target.contact_email or f"security@{target.hostname}"
    subject = f"Request for Authorized Security Assessment — {target.hostname}"
    body = (
        f"Hello {target.organization_name} Security Team,\n\n"
        f"We are reaching out to request explicit written permission before conducting "
        f"any security assessment of {target.canonical_url}.\n\n"
        "No active testing has been performed. If you would like us to proceed, please "
        "reply confirming:\n"
        "1. In-scope domains and paths\n"
        "2. Excluded domains/paths (e.g. /admin, payments)\n"
        "3. Permitted test types (e.g. passive web baseline only)\n"
        "4. Rate limit and valid testing window (start & expiry dates)\n"
        "5. Preferred contact for reporting findings\n\n"
        "Thank you,\n"
        "CyberSentinel Security Team"
    )
    record_audit_log(
        db,
        actor="api-user",
        action="target.permission_request_draft",
        resource_type="target",
        resource_id=target.id,
        decision=AuditDecision.INFO,
        reason="Generated written-permission outreach draft (target remains passive_only).",
        metadata={"recipient": recipient},
    )
    db.commit()
    return {
        "target_id": target.id,
        "recipient": recipient,
        "subject": subject,
        "body": body,
        "note": "Draft only — review and send manually. Target remains passive_only.",
    }
