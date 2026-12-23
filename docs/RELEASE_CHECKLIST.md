# CyberSentinel — MVP Release Checklist (Phase 8)

## Security & Authorization Verification
- [x] Passive discovery never authorizes or triggers active scans.
- [x] Server-side authorization gate checked at job creation AND immediately before scanner execution.
- [x] SSRF, loopback, private, link-local / cloud metadata (`169.254.169.254`), DNS rebinding, and out-of-scope redirects blocked in Authorized Mode.
- [x] Direct `PATCH /api/v1/targets/{id}` with `status="authorized"` rejected.
- [x] Evidence and PDF report paths protected against directory traversal; `.evidence/` and `.reports/` gitignored.
- [x] Scanners run with minimal allowlisted environment (no app secrets) and 10 MB raw output cap.
- [x] AI workflow wraps untrusted content in `<untrusted_scanner_evidence>` delimiters and enforces token budget guard.
- [x] Responsible disclosures are draft-only until explicit human approval (`403` on unapproved send).
- [x] API & Nginx set `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: no-referrer`.

## Engineering & Operations Verification
- [x] Alembic migrations `0001` through `0006` apply cleanly to PostgreSQL 16.
- [x] GitHub Actions CI configured (`.github/workflows/ci.yml`).
- [ ] Confirm both rebuilt containers run with nonzero UIDs and serve the dashboard and health endpoint.
- [x] Prometheus `/metrics` endpoint and `monitoring/prometheus.yml` added.
- [x] Operations runbook (`docs/RUNBOOK_OPERATIONS.md`) documented.

- [ ] Verify the provisioned Grafana dashboard shows all six metrics after starting the monitoring profile.

## Known MVP Limitations (Explicitly Recorded)
- **Authentication / RBAC (`OQ-01`):** User login/JWT/multi-tenant RBAC should be added before exposing the dashboard beyond a controlled single-owner/local environment.
- **External live connectors:** RDAP/CT polling, Celery beat worker deployment, and live OWASP ZAP/Semgrep/Trivy/Gitleaks binaries are wired behind clean adapter interfaces and report explicit unavailability when not installed.
- **Vector embeddings (`OQ-02`):** Phase 5 uses PostgreSQL lexical/CWE ranking; `pgvector` or `Qdrant` can be plugged behind `knowledge_service.search_knowledge()` when semantic embeddings are added.
- **Email delivery:** `POST /api/v1/disclosures/{id}/send` records human-approved send state without autonomous external SMTP dispatch until an approved email adapter is configured.
