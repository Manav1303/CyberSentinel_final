# CyberSentinel — MVP Release Checklist (Phase 8)

## Published checkpoint

[Run 52710473824](https://github.com/Manav1303/CyberSentinel_final/actions/runs/52710473824)
passed for `61d7dd5908d821b6077046158a2287f2c3b8754b` on attempt 1. The release
checker confirmed all 20 required steps. Verify each later commit separately.

[GitHub Actions run 52558275160](https://github.com/Manav1303/CyberSentinel_final/actions/runs/52558275160)
passed on attempt 1 for `bc881163f4d7881674d7aa1caf57f8add26df8f5`.
All three jobs completed successfully. The 20 required steps included both
browser passes, non-root container checks, a disposable PostgreSQL restore,
file persistence, a synthetic inventory comparison and monitoring checks.
This result applies only to that commit and the CI environment.

## Current release gates

The historical MVP checks below describe earlier work. Attach results to the
exact commit being deployed before marking any live gate complete.

- [x] Compare six dashboard expressions with metrics generated from synthetic data.
- [x] Verify Compose mounts, Grafana provisioning and Prometheus configuration offline.
- [x] Rehearse a separate SQLite restore of 101 reports and 101 evidence files.
- [x] Simulate independent v3 checkpoint recovery and repeat downloads without provider calls.
- [x] Confirm CI passed on published commit `bc88116`.
- [x] Verify published revision `61d7dd5` using the runbook's release check.
- [x] Rehearse migration 0006 recovery with a synthetic report, database backup and matching file.
- [ ] Rebuild containers and confirm the deployed version and process users.
- [ ] Verify hosted sign-in with approved accounts and the configured roles.
- [ ] Restore a protected PostgreSQL backup and both volumes to an isolated environment.
- [ ] Record hosted latency, availability, dashboard rendering and rollback results.
- [ ] Record the real independent v3 result and complete deferred human review before promotion.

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
- **Authentication / RBAC (`OQ-01`):** Shared login and account roles have offline coverage. Confirm hosted Google sign-in and role enforcement before opening access. Multi-tenant isolation remains unverified.
- **External live connectors:** RDAP/CT polling, Celery beat worker deployment, and live OWASP ZAP/Semgrep/Trivy/Gitleaks binaries are wired behind clean adapter interfaces and report explicit unavailability when not installed.
- **Vector embeddings (`OQ-02`):** Phase 5 uses PostgreSQL lexical/CWE ranking; `pgvector` or `Qdrant` can be plugged behind `knowledge_service.search_knowledge()` when semantic embeddings are added.
- **Email delivery:** `POST /api/v1/disclosures/{id}/send` records human-approved send state without autonomous external SMTP dispatch until an approved email adapter is configured.
