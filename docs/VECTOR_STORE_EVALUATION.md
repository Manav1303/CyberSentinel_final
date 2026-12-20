# Vector Store Evaluation (OQ-02): Qdrant vs pgvector

| Criterion | PostgreSQL + Relational/Lexical (Phase 5 baseline) | pgvector | Qdrant |
|---|---|---|---|
| Operational complexity | None (reuses existing Postgres 16) | Low (Postgres extension) | Medium (separate container/service) |
| Exact CWE / CVE / license filtering | Native SQL | Native SQL | Payload filters |
| Semantic vector search | Keyword/CWE overlap only | Yes (IVFFlat / HNSW) | Yes (HNSW, optimized) |
| Backup & transactional consistency | Single DB backup | Single DB backup | Separate backup pipeline |
| Best fit | MVP / small curated corpus (<10k chunks) | Small–medium corpus, single-DB ops | Large-scale multi-tenant RAG |

## Phase 5 Decision
- Start with the **PostgreSQL-backed knowledge store** (`knowledge_documents` + `knowledge_chunks`) with exact CWE matching and lexical ranking so Phase 5 runs deterministically with zero external embedding API cost or extra container overhead.
- Upgrade path: add `pgvector` or `Qdrant` behind `knowledge_service.search_knowledge()` when semantic embedding retrieval is benchmarked against the evaluation dataset.
