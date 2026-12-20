# Open Questions & Confirmed Environment Decisions

| ID | Topic | Decision / Status | Target Phase | Status |
|---|---|---|---|---|
| **OQ-01** | Authentication strategy | **Option B selected:** OAuth / OIDC (`OIDC_ISSUER_URL`, `OIDC_CLIENT_ID`, `OIDC_AUDIENCE` placeholders added). Provider credentials to be supplied when connecting IdP. | Post-MVP | Decided (awaiting IdP credentials) |
| **OQ-02** | Vector store selection | Evaluated `Qdrant` vs `pgvector` in `docs/VECTOR_STORE_EVALUATION.md`; Postgres lexical/CWE baseline adopted for Phase 5. | Phase 5 | Evaluated |
| **OQ-03** | Authorization evidence & legal review | Define formal verification workflow and legal terms before enabling external Authorized Assessment Mode. | Pre-external | Open |
| **OQ-04** | Deployment provider | **Railway / Render selected** (`render.yaml` Blueprint added; Dockerfiles compatible with both). | Phase 8 | Decided |
| **OQ-05** | Local Docker availability | Docker 29.10.2 / Compose v5.8.1 running; Postgres mapped to host port `5433`. | Phase 1 | Resolved |
| **OQ-06** | Primary LLM provider | **Google AI Studio (Gemini)** selected (`GeminiProvider` added; set `GEMINI_API_KEY` in `.env`). OpenAI & Ollama remain supported. | Phase 4 | Decided |
| **OQ-07** | Live scanner tools | **Both local CLI and Docker fallback** enabled for `semgrep`, `trivy`, `gitleaks`; `zap` via Docker + OWASP Juice Shop (`--profile lab`). | Phase 3 | Decided |
| **OQ-08** | Disclosure email delivery | **Option A (draft/record-only)** with **Manual Send Required** alert banner and **Copy Draft** button in dashboard. | Phase 6 | Decided |
| **OQ-09** | Evidence & report storage | **Keep local disk** (`backend/.evidence/`, `backend/.reports/`, gitignored). | Phase 3 / 6 | Decided |
