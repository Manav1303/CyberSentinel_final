# Handover Notes

**Last updated:** 2026-12-20  
**Completed phase:** Phase 4 — Agentic AI Architecture  
**Next phase:** Phase 5 — RAG, Correlation & Remediation Intelligence

## What was done in Phase 4
- Added `langgraph==0.2.69` to `backend/requirements.txt` and installed in `backend/.venv`.
- Added LLM provider settings to `backend/app/core/config.py` and `.env.example` (`LLM_PROVIDER`, `OPENAI_*`, `OLLAMA_*`, timeout, retry, max output tokens).
- Added `AgentRun` model in `backend/app/models/entities.py` and applied Alembic migration `0004_phase4_agent_runs`.
- Implemented `OpenAIProvider` and `OllamaProvider` in `backend/app/agents/providers.py` (never logging secrets; explicit `LLMProviderError` when misconfigured or unreachable).
- Implemented bounded 5-node LangGraph workflow in `backend/app/agents/workflow.py` (`analyze_finding` → `validate_evidence` → `assess_risk` → `propose_remediation` → `prepare_report`) with `<untrusted_scanner_evidence>` wrapping and strict `observed_evidence` vs `ai_inference` separation.
- Implemented `backend/app/services/agent_service.py` and `backend/app/api/v1/agents.py` (`/api/v1/agents/investigate/{finding_id}`, `/api/v1/agents/runs`, `/api/v1/agents/runs/{run_id}`).
- Added `backend/tests/test_agents.py` covering end-to-end LangGraph execution, prompt-injection resistance, failure traceability, and missing OpenAI key rejection.

## Verification results
- `alembic upgrade head`: applied `0004_phase4_agent_runs`.
- `ruff check .`: passed (0 errors).
- `pytest -v`: **22 passed** (3 new Phase 4 tests + 19 Phase 1–3 tests).

## Next steps (Phase 5)
1. Resolve `OQ-02` (Qdrant vs pgvector; or implement lightweight relational/vector-ready abstraction).
2. Add knowledge base ingestion with provenance, retrieval integration, explainable vulnerability correlations, and framework-aware remediation guidance.
