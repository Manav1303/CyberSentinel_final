from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import (
    Finding,
    FindingSeverity,
    Remediation,
    RemediationReviewState,
    VulnerabilityRelation,
)
from app.services.knowledge_service import search_knowledge

_SEVERITY_BASE_SCORE: dict[FindingSeverity, float] = {
    FindingSeverity.CRITICAL: 9.0,
    FindingSeverity.HIGH: 7.5,
    FindingSeverity.MEDIUM: 5.0,
    FindingSeverity.LOW: 2.5,
    FindingSeverity.INFO: 1.0,
}

_CONFIDENCE_MULTIPLIER: dict[str, float] = {
    "high": 1.0,
    "medium": 0.85,
    "low": 0.65,
}

_FRAMEWORK_GUIDANCE: dict[str, dict[str, str]] = {
    "fastapi": {
        "CWE-89": (
            "Use SQLAlchemy parameterized queries (`select(...).where(Model.col == val)`) "
            "instead of string interpolation or raw SQL f-strings."
        ),
        "CWE-693": (
            "Add a FastAPI middleware setting `X-Content-Type-Options: nosniff`, "
            "`X-Frame-Options: DENY`, and a strict `Content-Security-Policy` header."
        ),
        "CWE-798": (
            "Move credentials to environment variables loaded via `pydantic-settings` "
            "and rotate the exposed secret immediately."
        ),
    },
    "react": {
        "CWE-79": (
            "Avoid `dangerouslySetInnerHTML`; rely on React's default escaping or "
            "sanitize untrusted HTML with DOMPurify before rendering."
        ),
        "CWE-693": (
            "Serve the built SPA behind a reverse proxy or CDN configured with "
            "`Content-Security-Policy` and `X-Content-Type-Options: nosniff`."
        ),
    },
    "express": {
        "CWE-693": (
            "Install and enable `helmet()` middleware in Express to apply standard "
            "HTTP security headers."
        ),
        "CWE-89": (
            "Use parameterized queries or an ORM instead of concatenating request input "
            "into SQL strings."
        ),
    },
}


@dataclass(frozen=True)
class RiskScoreResult:
    score: float
    priority: str
    factors: dict[str, object]


def score_finding_risk(finding: Finding, *, correlation_count: int = 0) -> RiskScoreResult:
    """Compute an explainable contextual risk score (0.0–10.0) with visible factors."""
    base = _SEVERITY_BASE_SCORE.get(finding.severity, 1.0)
    conf_key = (finding.confidence or "medium").lower().strip()
    conf_mult = _CONFIDENCE_MULTIPLIER.get(conf_key, 0.85)
    cwe_known = bool(finding.cwe_id)
    cve_bonus = 0.5 if finding.cve_id else 0.0
    corr_bonus = min(1.0, correlation_count * 0.25)

    raw_score = min(10.0, round(base * conf_mult + cve_bonus + corr_bonus, 2))
    if raw_score >= 8.0:
        priority = "critical"
    elif raw_score >= 6.0:
        priority = "high"
    elif raw_score >= 3.5:
        priority = "medium"
    else:
        priority = "low"

    return RiskScoreResult(
        score=raw_score,
        priority=priority,
        factors={
            "severity": finding.severity.value,
            "base_score": base,
            "confidence": conf_key,
            "confidence_multiplier": conf_mult,
            "cwe_mapping": finding.cwe_id or "unknown",
            "cve_mapping": finding.cve_id or "unknown",
            "cwe_known": cwe_known,
            "correlation_count": correlation_count,
            "correlation_bonus": corr_bonus,
        },
    )


def correlate_target_findings(db: Session, *, target_id: str) -> list[VulnerabilityRelation]:
    """Build explainable duplicate and shared-root-cause links among a target's findings."""
    findings = list(
        db.scalars(select(Finding).where(Finding.target_id == target_id)).all()
    )
    created: list[VulnerabilityRelation] = []

    for i in range(len(findings)):
        for j in range(i + 1, len(findings)):
            a, b = findings[i], findings[j]
            relation_type: str | None = None
            explanation = ""
            confidence = "medium"

            if a.rule_id == b.rule_id and a.location == b.location:
                relation_type = "duplicate"
                explanation = (
                    f"Both findings share rule '{a.rule_id}' at location '{a.location}'."
                )
                confidence = "high"
            elif a.cwe_id and b.cwe_id and a.cwe_id.upper() == b.cwe_id.upper():
                relation_type = "shared_root_cause"
                explanation = (
                    f"Both findings map to the same weakness class ({a.cwe_id.upper()})."
                )
                confidence = "high"
            elif a.location == b.location:
                relation_type = "same_location"
                explanation = f"Both findings affect the same location '{a.location}'."
                confidence = "medium"

            if relation_type is None:
                continue

            existing = db.scalar(
                select(VulnerabilityRelation).where(
                    VulnerabilityRelation.source_finding_id == a.id,
                    VulnerabilityRelation.target_finding_id == b.id,
                    VulnerabilityRelation.relation_type == relation_type,
                )
            )
            if existing is not None:
                continue

            rel = VulnerabilityRelation(
                source_finding_id=a.id,
                target_finding_id=b.id,
                relation_type=relation_type,
                explanation=explanation,
                confidence=confidence,
            )
            db.add(rel)
            created.append(rel)

    db.commit()
    for rel in created:
        db.refresh(rel)
    return created


def generate_grounded_remediation(
    db: Session, *, finding_id: str, framework: str = "generic"
) -> Remediation:
    """Create a framework-aware remediation proposal grounded in retrieved knowledge."""
    finding = db.get(Finding, finding_id)
    if finding is None:
        raise ValueError("Finding not found.")

    fw = framework.strip().lower() or "generic"
    query = f"{finding.title} {finding.description} {finding.cwe_id or ''} {fw}"
    refs = search_knowledge(db, query=query, cwe_id=finding.cwe_id, limit=3)

    corr_count = len(
        list(
            db.scalars(
                select(VulnerabilityRelation).where(
                    (VulnerabilityRelation.source_finding_id == finding.id)
                    | (VulnerabilityRelation.target_finding_id == finding.id)
                )
            ).all()
        )
    )
    risk = score_finding_risk(finding, correlation_count=corr_count)

    cwe_key = (finding.cwe_id or "").upper()
    specific_hint = _FRAMEWORK_GUIDANCE.get(fw, {}).get(cwe_key)
    if specific_hint:
        recommendation = specific_hint
    elif finding.remediation_hint:
        recommendation = finding.remediation_hint
    else:
        recommendation = (
            "No exact framework-specific rule matched. Review the retrieved security "
            "references, design a minimal fix in a staging branch, run tests, and obtain "
            "developer approval before deploying."
        )

    ref_payload = [
        {
            "document_id": r.document_id,
            "source_name": r.source_name,
            "source_version": r.source_version,
            "source_url": r.source_url or "",
            "title": r.title,
            "license_info": r.license_info,
        }
        for r in refs
    ]

    proposed_patch = (
        f"# Proposed guidance for {fw} ({cwe_key or 'unmapped CWE'})\n"
        f"# Location: {finding.location}\n"
        f"# Action: {recommendation}\n"
        "# Note: Never apply directly to production; test in CI/staging first."
    )

    remediation = Remediation(
        finding_id=finding.id,
        framework=fw,
        recommendation=recommendation,
        proposed_patch=proposed_patch,
        references=ref_payload,
        review_state=RemediationReviewState.PROPOSED,
        risk_score=str(risk.score),
        risk_factors=risk.factors,
    )
    db.add(remediation)
    db.commit()
    db.refresh(remediation)
    return remediation
