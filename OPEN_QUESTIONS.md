# Open Questions

Unresolved architectural, product, or operational decisions are recorded here before committing to them.

| ID | Topic | Question / Decision Needed | Target Phase | Status |
|---|---|---|---|---|
| **OQ-01** | Authentication strategy | Confirm exact auth mechanism (e.g., JWT + local user accounts vs OIDC/SSO) before building user-scoped target ownership. | Phase 2 / Phase 7 | Open |
| **OQ-02** | Vector store selection | Evaluate `Qdrant` vs `pgvector` for RAG evidence/knowledge retrieval before Phase 5 implementation. | Phase 5 | Evaluated (see `docs/VECTOR_STORE_EVALUATION.md`; Postgres baseline adopted for Phase 5) |
| **OQ-03** | Authorization evidence & legal review | Define formal verification workflow and legal terms required before enabling external Authorized Assessment Mode. | Pre-external | Open |
| **OQ-04** | Deployment provider | Select hosting/deployment provider and secret manager prior to production hardening. | Phase 8 | Open |
| **OQ-05** | Local Docker availability | Verify Docker Desktop is running and `docker` CLI is available. | Phase 1 | Resolved (Docker 29.10.2 / Compose v5.8.1 running; Postgres mapped to host port 5433) |
