# Handover Notes

**Last updated:** 2026-12-20  
**Completed phase:** Phase 4 (left-out items closed) & Phase 5 — RAG, Correlation & Remediation Intelligence  
**Next phase:** Phase 6 — Website Intelligence & Automation

## What was completed
### Phase 4 audit & left-out tasks
- Verified `pip check`: no broken dependencies in `backend/.venv`.
- Added `llm_max_total_tokens` budget guard in `backend/app/core/config.py` and `backend/app/services/agent_service.py`.
- Added `estimate_cost_usd()` helper in `backend/app/agents/providers.py` logged in `audit_logs` metadata.
- Added false-positive fixture evaluation and token budget guard tests in `backend/tests/test_agents.py`.

### Phase 5 implementation
- Added `KnowledgeDocument`, `KnowledgeChunk`, `VulnerabilityRelation`, and `Remediation` models in `backend/app/models/entities.py` and applied Alembic migration `0005_phase5_rag_correlation`.
- Documented Qdrant vs pgvector evaluation in `docs/VECTOR_STORE_EVALUATION.md` (updated `OQ-02`).
- Built `backend/app/services/knowledge_service.py` (provenance-preserving ingestion, chunking, CWE/keyword extraction, ranked retrieval).
- Built `backend/app/services/correlation_service.py` (explainable duplicate/shared-root-cause correlation, contextual risk scoring with visible factors, explicit `"unknown"` CWE/CVE mappings, and framework-aware remediation proposals defaulting to `review_state="proposed"`).
- Added API routes in `backend/app/api/v1/intelligence.py` (`/api/v1/knowledge/*`, `/api/v1/findings/correlate`, `/api/v1/findings/{id}/relations`, `/api/v1/findings/{id}/remediation`, `/api/v1/remediations*`).
- Added `backend/tests/test_intelligence.py` covering retrieval hit@1 evaluation dataset, correlation explainability, risk factors, unknown mappings, and developer review workflow.

## Verification results
- `pip check`: No broken requirements found.
- `alembic upgrade head`: applied `0005_phase5_rag_correlation`.
- `ruff check .`: passed (0 errors).
- `pytest -v`: **25 passed** (22 Phase 1–4 tests + 1 new Phase 4 FP/budget test + 2 Phase 5 intelligence/eval tests).

## Next steps (Phase 6)
1. Implement passive discovery models & connectors (strictly separate from authorization/scanning).
2. Implement PDF report generation, draft-only responsible disclosure workflow, and authorized retest/closure tracking.
