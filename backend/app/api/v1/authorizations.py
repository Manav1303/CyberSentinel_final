from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database.session import get_db
from app.models.entities import (
    AuditDecision,
    AuditLog,
    Authorization,
    AuthorizationStatus,
    ScopeRule,
    Target,
    TargetStatus,
)
from app.schemas.authorizations import (
    AuditLogRead,
    AuthorizationCheckRequest,
    AuthorizationCheckResponse,
    AuthorizationCreate,
    AuthorizationRead,
)
from app.services.authorization_service import (
    evaluate_assessment_authorization,
    record_audit_log,
)

router = APIRouter(tags=["authorizations"])


@router.post(
    "/authorizations",
    response_model=AuthorizationRead,
    status_code=status.HTTP_201_CREATED,
)
def create_authorization(
    payload: AuthorizationCreate, db: Annotated[Session, Depends(get_db)]
) -> Authorization:
    target = db.get(Target, payload.target_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target not found.")

    now = datetime.now(UTC)
    expires_at = (
        payload.expires_at.replace(tzinfo=UTC)
        if payload.expires_at.tzinfo is None
        else payload.expires_at.astimezone(UTC)
    )
    for rule_in in payload.scope_rules:
        rule_exp = (
            rule_in.expires_at.replace(tzinfo=UTC)
            if rule_in.expires_at.tzinfo is None
            else rule_in.expires_at.astimezone(UTC)
        )
        if rule_exp > expires_at:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Scope rule expires_at cannot exceed parent authorization expires_at.",
            )

    auth_status = (
        AuthorizationStatus.ACTIVE if expires_at > now else AuthorizationStatus.EXPIRED
    )

    authorization = Authorization(
        target_id=target.id,
        evidence_reference=payload.evidence_reference,
        authority_notes=payload.authority_notes,
        verified_by=payload.verified_by,
        status=auth_status,
        valid_from=payload.valid_from,
        expires_at=payload.expires_at,
    )
    db.add(authorization)
    db.flush()

    for rule_in in payload.scope_rules:
        db.add(
            ScopeRule(
                authorization_id=authorization.id,
                allowed_hosts=rule_in.allowed_hosts,
                allowed_paths=rule_in.allowed_paths,
                excluded_paths=rule_in.excluded_paths,
                allowed_test_types=rule_in.allowed_test_types,
                max_requests_per_minute=rule_in.max_requests_per_minute,
                max_concurrency=rule_in.max_concurrency,
                expires_at=rule_in.expires_at,
            )
        )

    if auth_status == AuthorizationStatus.ACTIVE:
        target.status = TargetStatus.AUTHORIZED
    else:
        target.status = TargetStatus.EXPIRED

    record_audit_log(
        db,
        actor=payload.verified_by,
        action="authorization.create",
        resource_type="authorization",
        resource_id=authorization.id,
        decision=AuditDecision.INFO,
        reason=f"Created authorization with status '{auth_status.value}'.",
        metadata={"target_id": target.id, "evidence_reference": payload.evidence_reference},
    )
    db.commit()

    stmt = (
        select(Authorization)
        .options(selectinload(Authorization.scope_rules))
        .where(Authorization.id == authorization.id)
    )
    return db.scalar(stmt)  # type: ignore[return-value]


@router.get("/authorizations", response_model=list[AuthorizationRead])
def list_authorizations(
    db: Annotated[Session, Depends(get_db)],
    target_id: str | None = None,
) -> list[Authorization]:
    stmt = (
        select(Authorization)
        .options(selectinload(Authorization.scope_rules))
        .order_by(Authorization.created_at.desc())
    )
    if target_id:
        stmt = stmt.where(Authorization.target_id == target_id)
    return list(db.scalars(stmt).all())


@router.get("/authorizations/{authorization_id}", response_model=AuthorizationRead)
def get_authorization(
    authorization_id: str, db: Annotated[Session, Depends(get_db)]
) -> Authorization:
    stmt = (
        select(Authorization)
        .options(selectinload(Authorization.scope_rules))
        .where(Authorization.id == authorization_id)
    )
    authorization = db.scalar(stmt)
    if authorization is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Authorization not found."
        )
    return authorization


@router.post("/authorizations/{authorization_id}/revoke", response_model=AuthorizationRead)
def revoke_authorization(
    authorization_id: str, db: Annotated[Session, Depends(get_db)]
) -> Authorization:
    stmt = (
        select(Authorization)
        .options(selectinload(Authorization.scope_rules))
        .where(Authorization.id == authorization_id)
    )
    authorization = db.scalar(stmt)
    if authorization is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Authorization not found."
        )

    authorization.status = AuthorizationStatus.REVOKED
    target = db.get(Target, authorization.target_id)
    if target is not None:
        target.status = TargetStatus.REVOKED

    record_audit_log(
        db,
        actor="api-user",
        action="authorization.revoke",
        resource_type="authorization",
        resource_id=authorization.id,
        decision=AuditDecision.INFO,
        reason="Authorization revoked; target set to revoked.",
        metadata={"target_id": authorization.target_id},
    )
    db.commit()
    db.refresh(authorization)
    return authorization


@router.post("/authorizations/check", response_model=AuthorizationCheckResponse)
def check_authorization(
    payload: AuthorizationCheckRequest, db: Annotated[Session, Depends(get_db)]
) -> AuthorizationCheckResponse:
    decision = evaluate_assessment_authorization(
        db,
        target_id=payload.target_id,
        requested_url=payload.requested_url,
        test_type=payload.test_type,
        actor=payload.actor,
    )
    return AuthorizationCheckResponse(
        allowed=decision.allowed,
        reason=decision.reason,
        target_id=decision.target_id,
        authorization_id=decision.authorization_id,
        max_requests_per_minute=decision.max_requests_per_minute,
        max_concurrency=decision.max_concurrency,
    )


@router.get("/audit-logs", response_model=list[AuditLogRead])
def list_audit_logs(db: Annotated[Session, Depends(get_db)]) -> list[AuditLog]:
    stmt = select(AuditLog).order_by(AuditLog.created_at.desc()).limit(100)
    return list(db.scalars(stmt).all())
