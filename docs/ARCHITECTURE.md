# CyberSentinel — System Architecture

## Logical layers
1. **Frontend:** React + TypeScript dashboard.
2. **API:** FastAPI, authentication, RBAC, validation and business services.
3. **Policy boundary:** authorization and scope decision service; deny by default.
4. **Data:** PostgreSQL for transactional records; object storage for protected evidence; Qdrant for RAG vectors when introduced.
5. **Jobs:** Redis + Celery for background work and scheduling.
6. **Workflow:** LangGraph orchestrates bounded agent tasks.
7. **Model providers:** OpenAI API and Ollama/local models behind a provider interface.
8. **Tool adapters:** ZAP, Semgrep, Trivy, Gitleaks and later carefully scoped tools.
9. **Observability:** structured logs, metrics, Prometheus and Grafana.

## Main flows

### Passive discovery
Permitted public source → discovery connector → normalization/deduplication → domain observations and fingerprints → inventory/timeline → dashboard.

This flow does not invoke scanners.

### Authorized assessment
User request → API validation → authorization/scope service → job creation → worker revalidates authorization → isolated scanner adapter → normalized findings/evidence → AI analysis and validation → risk correlation → report/remediation → dashboard.

Any failed authorization check stops the workflow.

### Remediation and retest
Developer/customer records fix → status update → schedule retest only if authorization remains valid → compare findings → resolved/still present/inconclusive → closure report.

### Responsible disclosure
Validated finding → disclosure draft → human reviews recipient, policy, evidence and wording → explicit send approval → delivery record and follow-up. No autonomous mass mailing.

## Suggested monorepo (grow incrementally)
```text
cybersentinel/
├── AGENTS.md
├── README.md
├── .env.example
├── .gitignore
├── docker-compose.yml
├── docs/
│   ├── PROJECT_MASTER.md
│   ├── ROADMAP_0-8.md
│   ├── ARCHITECTURE.md
│   ├── SECURITY_GUARDRAILS.md
│   ├── TECH_STACK.md
│   ├── DATA_MODEL.md
│   └── phases/
├── frontend/
│   └── src/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── database/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── workers/
│   │   ├── scanners/
│   │   ├── agents/
│   │   └── integrations/
│   ├── alembic/
│   └── tests/
├── infrastructure/
├── monitoring/
└── scripts/
```

This is a target structure, not an instruction to create every folder immediately.
