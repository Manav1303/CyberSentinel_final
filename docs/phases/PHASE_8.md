# Phase 8 — Production Engineering & Release

**Objective:** secure and observable deployment of the MVP.

Tasks:
1. Harden containers, runtime users, filesystem and network policy.
2. Separate API, agent workers, Celery workers, scheduler and scanner sandboxes.
3. GitHub Actions: lint, type checks, unit/integration/e2e tests, dependency and image checks.
4. Secret management, TLS, secure cookies/tokens, CORS, headers and rate limits.
5. Database migrations, backup/restore and retention procedures.
6. Prometheus metrics, Grafana dashboards and structured logs.
7. Security tests for authorization bypass, SSRF, DNS rebinding, tenant isolation and upload handling.
8. Load/resilience tests appropriate to the expected MVP.
9. Cloud deployment to a controlled environment.
10. Deployment, rollback, incident response and recovery runbooks.
11. Final security review, demo and limitations documentation.

Deliverable: deployment-ready MVP with CI/CD, observability and tested recovery procedures.

Exit: no unresolved critical security issue; release and rollback checks pass.
