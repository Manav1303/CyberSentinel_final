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
