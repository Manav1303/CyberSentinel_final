from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.agents.providers import (
    LLMProvider,
    LLMProviderError,
    estimate_cost_usd,
    get_llm_provider,
)
from app.agents.workflow import build_investigation_graph
from app.core.config import get_settings
from app.models.entities import (
    AgentRun,
    AgentRunStatus,
    AuditDecision,
    Finding,
)
from app.services.authorization_service import record_audit_log
from app.services.knowledge_service import search_knowledge


class AgentWorkflowError(Exception):
    """Raised when an agent investigation cannot be started (e.g., finding missing)."""


def investigate_finding(
    db: Session,
    *,
    finding_id: str,
    provider: LLMProvider | None = None,
    actor: str = "api-user",
) -> AgentRun:
    finding = db.get(Finding, finding_id)
    if finding is None:
        raise AgentWorkflowError("Finding not found.")

    settings = get_settings()
    active_provider = provider or get_llm_provider()

    observed_evidence: dict[str, Any] = {
        "finding_id": finding.id,
        "scanner_name": finding.scanner_name,
        "rule_id": finding.rule_id,
        "title": finding.title,
        "description": finding.description,
        "severity": finding.severity.value,
        "confidence": finding.confidence,
        "cwe_id": finding.cwe_id,
        "cve_id": finding.cve_id,
        "location": finding.location,
        "evidence_id": finding.evidence_id,
    }

    run = AgentRun(
        workflow_name="finding_investigation",
        finding_id=finding.id,
        target_id=finding.target_id,
        provider=active_provider.provider_name,
        model=active_provider.model_name,
        status=AgentRunStatus.RUNNING,
        observed_evidence=observed_evidence,
        analysis_output={},
    )
    db.add(run)
    db.flush()

    try:
        graph = build_investigation_graph(
            active_provider,
            timeout_seconds=settings.llm_timeout_seconds,
            max_tokens=settings.llm_max_output_tokens,
            max_retries=settings.llm_max_retries,
        )
        final_state = graph.invoke(
            {
                "observed_evidence": observed_evidence,
                "finding_analysis": {},
                "validation_result": {},
                "risk_assessment": {},
                "remediation_proposal": {},
                "report_section": {},
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "latency_ms": 0,
            }
        )
    except LLMProviderError as exc:
        run.status = AgentRunStatus.FAILED
        run.error_message = str(exc)
        run.completed_at = datetime.now(UTC)
        record_audit_log(
            db,
            actor=actor,
            action="agent.investigate",
            resource_type="agent_run",
            resource_id=run.id,
            decision=AuditDecision.INFO,
            reason=f"Agent workflow failed: {exc}",
            metadata={"finding_id": finding.id, "provider": run.provider},
        )
        db.commit()
        db.refresh(run)
        return run

    total_tokens = int(final_state["prompt_tokens"]) + int(final_state["completion_tokens"])
    if total_tokens > settings.llm_max_total_tokens:
        run.status = AgentRunStatus.FAILED
        run.prompt_tokens = int(final_state["prompt_tokens"])
        run.completion_tokens = int(final_state["completion_tokens"])
        run.latency_ms = int(final_state["latency_ms"])
        run.error_message = (
            f"Token budget exceeded ({total_tokens} > {settings.llm_max_total_tokens})."
        )
        run.completed_at = datetime.now(UTC)
        db.commit()
        db.refresh(run)
        return run

    # Attach background locally after generation. No knowledge excerpts go to the provider.
    references = []
    if finding.cwe_id and finding.cwe_id.strip():
        code = finding.cwe_id.strip().upper()
        for ref in search_knowledge(db, query="", cwe_id=code, limit=3):
            if code in ref.cwe_ids:
                references.append({
                    "document_id": ref.document_id, "chunk_id": ref.chunk_id,
                    "source": ref.source_name, "version": ref.source_version,
                    "title": ref.title, "cwe": code,
                })
    run.analysis_output = {
        **final_state["report_section"],
        "local_review": {
            "background": references,
            "confidence": finding.confidence,
            "needs_review": True,
            "guidance": (
                "Compare the proposal with the linked evidence and references. "
                  "Verify the expected result in staging before recording a resolution."
                if references and finding.evidence_id else
                "Require developer review. "
                  + ("Link the original evidence. " if not finding.evidence_id else "")
                  + ("Check an applicable reference. " if not references else "")
                  + "Keep the proposal provisional until verified in staging."
            ),
        },
    }
    run.prompt_tokens = int(final_state["prompt_tokens"])
    run.completion_tokens = int(final_state["completion_tokens"])
    run.latency_ms = int(final_state["latency_ms"])
    run.status = AgentRunStatus.COMPLETED
    run.completed_at = datetime.now(UTC)

    estimated_cost = estimate_cost_usd(
        run.provider, run.model, run.prompt_tokens, run.completion_tokens
    )
    record_audit_log(
        db,
        actor=actor,
        action="agent.investigate",
        resource_type="agent_run",
        resource_id=run.id,
        decision=AuditDecision.INFO,
        reason="Completed bounded finding investigation workflow.",
        metadata={
            "finding_id": finding.id,
            "provider": run.provider,
            "model": run.model,
            "prompt_tokens": run.prompt_tokens,
            "completion_tokens": run.completion_tokens,
            "estimated_cost_usd": estimated_cost,
        },
    )
    db.commit()
    db.refresh(run)
    return run
