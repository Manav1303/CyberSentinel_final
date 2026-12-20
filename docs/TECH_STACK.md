# CyberSentinel — Technology Stack

| Layer | Selected technology | Adoption |
|---|---|---|
| Frontend | React + TypeScript + Vite | Phase 1 |
| Styling/UI | Tailwind CSS + shadcn/ui | Phase 1/7 |
| Charts/workflow UI | Recharts + React Flow | Phase 7 |
| Backend | Python + FastAPI | Phase 1 |
| Database | PostgreSQL | Phase 1 |
| ORM/migrations | SQLAlchemy + Alembic | Phase 1 |
| Cache/queue | Redis | Foundation; activate with workers later |
| Background jobs | Celery | Phase 6 |
| Agent orchestration | LangGraph | Phase 4 |
| Cloud LLM | OpenAI API | Phase 4 |
| Local LLM | Ollama | Phase 4 |
| Vector search | Qdrant (evaluate pgvector before finalizing) | Phase 5 |
| Passive domain intelligence | RDAP, Certificate Transparency and permitted public sources | Phase 6 |
| Web scanner | OWASP ZAP | Phase 3 |
| Static analysis | Semgrep | Phase 3 |
| Dependency/container/IaC analysis | Trivy | Phase 3 |
| Secret scanning | Gitleaks | Phase 3 |
| Additional template scanner | Nuclei, carefully curated safe templates | Later Phase 3 |
| Containers | Docker + Docker Compose | Phase 1 onward |
| CI/CD | GitHub Actions | Phase 8 |
| Metrics/visualization | Prometheus + Grafana | Phase 8 |
| Testing | Pytest + Playwright | Throughout |
| Reports | Python PDF generation library | Phase 6 |
| Object storage | S3-compatible storage | When evidence volume requires it |
| Email | Resend or SMTP adapter | Phase 6, human approval required |

Do not install every package at the start. Add dependencies only when the relevant phase begins. Pin and review versions; keep secrets in environment/secret management, never in Git.
