from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.entities import (
    AuditDecision,
    KnowledgeDocument,
    Remediation,
    VulnerabilityRelation,
)
from app.schemas.intelligence import (
    CorrelateRequest,
    KnowledgeDocumentCreate,
    KnowledgeDocumentRead,
    KnowledgeSearchResult,
    RemediationRead,
    RemediationReviewUpdate,
    VulnerabilityRelationRead,
)
from app.services.authorization_service import record_audit_log
from app.services.correlation_service import (
    correlate_target_findings,
    generate_grounded_remediation,
)
from app.services.knowledge_service import ingest_document, search_knowledge

router = APIRouter(tags=["intelligence"])


@router.post(
    "/knowledge/documents",
    response_model=KnowledgeDocumentRead,
    status_code=status.HTTP_201_CREATED,
)
def create_knowledge_document(
    payload: KnowledgeDocumentCreate, db: Annotated[Session, Depends(get_db)]
) -> KnowledgeDocument:
    return ingest_document(
        db,
        source_name=payload.source_name,
        source_version=payload.source_version,
        source_url=payload.source_url,
        license_info=payload.license_info,
        title=payload.title,
        content=payload.content,
        tags=payload.tags,
    )


@router.get("/knowledge/documents", response_model=list[KnowledgeDocumentRead])
def list_knowledge_documents(
    db: Annotated[Session, Depends(get_db)],
) -> list[KnowledgeDocument]:
    stmt = select(KnowledgeDocument).order_by(KnowledgeDocument.created_at.desc())
    return list(db.scalars(stmt).all())


@router.get("/knowledge/search", response_model=list[KnowledgeSearchResult])
def search_knowledge_endpoint(
    db: Annotated[Session, Depends(get_db)],
    q: str = Query(..., min_length=1),
    cwe_id: str | None = None,
    limit: int = Query(default=5, ge=1, le=25),
) -> list[KnowledgeSearchResult]:
    results = search_knowledge(db, query=q, cwe_id=cwe_id, limit=limit)
    return [
        KnowledgeSearchResult(
            chunk_id=r.chunk_id,
            document_id=r.document_id,
            source_name=r.source_name,
            source_version=r.source_version,
            source_url=r.source_url,
            license_info=r.license_info,
            title=r.title,
            snippet=r.snippet,
            score=r.score,
            cwe_ids=r.cwe_ids,
        )
        for r in results
    ]


@router.post("/findings/correlate", response_model=list[VulnerabilityRelationRead])
def correlate_findings(
    payload: CorrelateRequest, db: Annotated[Session, Depends(get_db)]
) -> list[VulnerabilityRelation]:
    return correlate_target_findings(db, target_id=payload.target_id)


@router.get(
    "/findings/{finding_id}/relations", response_model=list[VulnerabilityRelationRead]
)
def get_finding_relations(
    finding_id: str, db: Annotated[Session, Depends(get_db)]
) -> list[VulnerabilityRelation]:
    stmt = select(VulnerabilityRelation).where(
        (VulnerabilityRelation.source_finding_id == finding_id)
        | (VulnerabilityRelation.target_finding_id == finding_id)
    )
    return list(db.scalars(stmt).all())


@router.post(
    "/findings/{finding_id}/remediation",
    response_model=RemediationRead,
    status_code=status.HTTP_201_CREATED,
)
def create_remediation(
    finding_id: str,
    db: Annotated[Session, Depends(get_db)],
    framework: str = Query(default="generic", max_length=64),
) -> Remediation:
    try:
        remediation = generate_grounded_remediation(
            db, finding_id=finding_id, framework=framework
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from exc
    return remediation


@router.get("/remediations", response_model=list[RemediationRead])
def list_remediations(
    db: Annotated[Session, Depends(get_db)],
    finding_id: str | None = None,
) -> list[Remediation]:
    stmt = select(Remediation).order_by(Remediation.created_at.desc())
    if finding_id:
        stmt = stmt.where(Remediation.finding_id == finding_id)
    return list(db.scalars(stmt).all())


@router.patch("/remediations/{remediation_id}/review", response_model=RemediationRead)
def review_remediation(
    remediation_id: str,
    payload: RemediationReviewUpdate,
    db: Annotated[Session, Depends(get_db)],
) -> Remediation:
    remediation = db.get(Remediation, remediation_id)
    if remediation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Remediation not found."
        )
    remediation.review_state = payload.review_state
    record_audit_log(
        db,
        actor="developer",
        action="remediation.review",
        resource_type="remediation",
        resource_id=remediation.id,
        decision=AuditDecision.INFO,
        reason=f"Remediation review state updated to '{payload.review_state.value}'.",
    )
    db.commit()
    db.refresh(remediation)
    return remediation
