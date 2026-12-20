# CyberSentinel — Complete Roadmap (Phases 0–8)

## Roadmap at a glance

| Phase | Name | Main outcome |
|---|---|---|
| 0 | Product & Engineering Readiness | Agreed requirements, architecture, threat model and build backlog |
| 1 | Foundation & Environment | Running React, FastAPI, PostgreSQL and local development environment |
| 2 | Targets, Inventory & Authorization | Asset inventory, evidence, scope policy and server-side authorization gateway |
| 3 | Security Scanner Integration | Isolated scanners and normalized, stored findings |
| 4 | Agentic AI Architecture | Controlled LangGraph workflows using hybrid cloud/local models |
| 5 | RAG, Correlation & Remediation Intelligence | Grounded security knowledge, risk context and fix recommendations |
| 6 | Website Intelligence & Automation | Passive discovery, scheduled jobs, reports and human-approved disclosure workflow |
| 7 | Dashboard & Analytics | Usable end-to-end product interface, timelines and analytics |
| 8 | Production Engineering & Release | Hardened deployment, CI/CD, observability, security testing and release |

The original plan used eight implementation phases (1–8). Phase 0 is added as a planning gate; the original implementation phases remain intact.

---

## Phase 0 — Product & Engineering Readiness
**Goal:** freeze the initial product boundary and create a buildable backlog before implementation.

Work:
- Confirm two pillars: passive website intelligence and authorized assessment/remediation.
- Confirm Lab Mode and Authorized Assessment Mode.
- Document authorization invariant and threat model.
- Define MVP vs later versions.
- Agree repository structure, API conventions, coding standards and environments.
- Create architecture, data model, security requirements, acceptance criteria and open-questions log.
- Select the first lab target and safe scanner profile.
- Define evaluation approach for scanner and AI quality.

Deliverable: approved project documentation pack and prioritized Phase 1 backlog.

Exit gate: no unresolved critical question about authorization, target scope, data handling or initial architecture.

## Phase 1 — Foundation & Environment Setup
**Goal:** a reproducible development environment with a working frontend, backend and database.

Work:
- Create monorepo and Git repository.
- Create React + TypeScript frontend.
- Create FastAPI backend.
- Configure PostgreSQL, SQLAlchemy and Alembic.
- Add Redis service for later background work; do not add unnecessary workers yet.
- Configure Docker Compose for local infrastructure.
- Add environment configuration and `.env.example`; exclude secrets.
- Add health endpoints and frontend-to-backend connectivity.
- Add basic logging, error handling, formatting and tests.

Deliverable: app starts locally; frontend reaches API; API can reach PostgreSQL; migrations run.

Exit gate: clean clone can follow documented steps and pass smoke tests.

## Phase 2 — Target, Inventory & Authorization Management
**Goal:** safely register targets and make authorization a mandatory control before any active assessment.

Work:
- Target registration and listing.
- Organization/owner and contact metadata.
- Operating mode selection: Lab or Authorized Assessment.
- Store authorization evidence and verification status.
- Define allowed domains, subdomains, paths, test types, exclusions, request limits, concurrency, validity period and expiry.
- Build server-side authorization decision service.
- Validate target, redirects, DNS resolutions and resolved addresses against scope.
- Add audit logs for authorization changes and assessment requests.
- Add target status: passive-only, authorization-pending, authorized, expired, revoked.
- Provide a safe lab allowlist and deny-by-default behavior.

Deliverable: target inventory and authorization gateway with tests.

Exit gate: attempts with missing, expired, revoked or out-of-scope permission are rejected; passive inventory remains usable without scan permission.

## Phase 3 — Security Scanner Integration
**Goal:** run controlled scanners and store normalized findings.

Work:
- Start with OWASP ZAP against the owner's isolated vulnerable lab.
- Add Semgrep for source-code/static analysis.
- Add Trivy for dependency/container/IaC checks as applicable.
- Add Gitleaks for secret detection in authorized repositories.
- Add Nuclei only later with carefully curated safe templates and strict scope controls.
- Build scanner adapter interface and isolated execution workers.
- Normalize output into a common finding schema while retaining raw scanner references.
- Persist scan jobs, tool versions, findings, evidence and execution metadata.
- Add rate limits, timeouts, resource limits and cancellation.
- Add scanner integration tests using fixtures and the lab.

Deliverable: reproducible lab assessment with normalized findings stored in PostgreSQL.

Exit gate: scanner cannot start without valid authorization; test fixtures parse correctly; lab scan results are reproducible.

## Phase 4 — Agentic AI Architecture
**Goal:** AI assists investigation and workflow coordination without becoming an authority or source of fabricated evidence.

Work:
- Add LangGraph workflow orchestration.
- Define typed workflow state and explicit agent contracts.
- Implement Finding Analysis/Detection Agent to explain scanner output.
- Implement Validation Agent to check evidence completeness and confidence.
- Implement Risk Assessment Agent for contextual prioritization.
- Implement Remediation Agent for proposed fixes.
- Configure hybrid model routing: OpenAI API and Ollama/local models.
- Add model selection, timeouts, retries, cost limits and traceability.
- Restrict agent tools to read-only evidence and approved internal actions.
- Add human approval gates for consequential actions.
- Store agent runs, inputs/outputs references, model metadata and errors.

Deliverable: one end-to-end, evidence-grounded multi-step workflow on lab findings.

Exit gate: no agent can authorize or expand a scan; outputs cite supplied evidence/knowledge; evaluation cases measure hallucinations and correctness.

## Phase 5 — RAG, Vulnerability Correlation & Remediation Intelligence
**Goal:** ground recommendations in curated security knowledge and connect findings to underlying risks.

Work:
- Build curated knowledge ingestion for OWASP Top 10, WSTG, ASVS, CWE, CVE/NVD and official framework documentation, respecting source terms.
- Chunk, embed, index and retrieve with Qdrant (or evaluate pgvector before committing).
- Keep source URL/version/date and retrieval provenance.
- Map findings to CWE/CVE/OWASP categories where supported.
- Build relationship model/graph for website, technology, framework, dependency, finding, CWE, CVE and remediation.
- Correlate duplicate or causally related findings.
- Add contextual risk scoring with transparent factors and confidence.
- Generate framework-specific remediation recommendations and proposed patches.
- Validate recommendations through static checks, tests and staging; require developer approval before application.
- Evaluate precision, recall, false-positive rate, citation quality and remediation correctness.

Deliverable: grounded remediation report and correlated risk view for lab findings.

Exit gate: recommendations include evidence and source references; unsupported mappings are marked unknown rather than invented.

## Phase 6 — Website Intelligence & Automation
**Goal:** add passive discovery and operational workflows without weakening authorization.

Workstream A — Passive website intelligence:
- Integrate RDAP for registration information where available.
- Use permitted Certificate Transparency and other public datasets.
- Support manual URL/domain submission.
- Track source, observation timestamp, first-seen date and domain registration date separately.
- Estimate launch date only when evidence supports it; store confidence and provenance.
- Collect passive public technology fingerprints.
- Find published security policies, disclosure policies and public contact details.
- Deduplicate domains and maintain observation history.
- Do not trigger active scanning from discovery.

Workstream B — Automation and reporting:
- Add Celery + Redis workers and scheduled jobs.
- Queue approved assessments only after authorization revalidation at execution time.
- Generate executive and technical PDF reports with evidence, severity, confidence, impact and remediation.
- Prepare responsible-disclosure email drafts.
- Verify policy/recipient context where possible; require human review and explicit approval before sending.
- Track report delivery, acknowledgement, remediation status and communication history.
- Add authorized retest scheduling and closure report generation.
- Add posture timeline snapshots.

Deliverable: passive discovery pipeline plus scheduled, permission-aware assessment/reporting lifecycle.

Exit gate: discovery never starts active scans; jobs revalidate authorization at run time; disclosure is human-approved; dates and confidence are not conflated.

## Phase 7 — Dashboard & Analytics
**Goal:** expose the full workflow in a clear and usable product interface.

Work:
- Overview dashboard: targets, authorization states, assessment history, findings by severity and recent activity.
- Website inventory and discovery queue.
- Target detail: domain intelligence, technology fingerprint, policy/contact information and timeline.
- Authorization management: evidence, scope, expiry and status.
- Assessment launch/status pages with explicit mode and scope summary.
- Findings list/detail: evidence, confidence, severity, CWE/CVE/OWASP mapping and related risks.
- Correlation/knowledge graph view.
- AI analysis and remediation view.
- Reports and disclosure approval inbox.
- Remediation tracking and retest history.
- Agent execution timeline and operational health.
- Responsive, accessible UI; loading, empty, error and permission-denied states.
- Role-aware visibility for sensitive evidence.

Deliverable: coherent end-to-end UI backed by real APIs (no mock success paths in production).

Exit gate: user can complete the MVP lifecycle through the UI and authorization state is always visible.

## Phase 8 — Production Engineering & Release
**Goal:** secure, observable and repeatable deployment.

Work:
- Harden Docker images, runtime users, secrets, network boundaries and storage.
- Separate API, workers, scheduler and scanner execution environments.
- Add GitHub Actions for linting, type checks, unit/integration tests, dependency and container checks.
- Add migration and backup/restore procedures.
- Add Prometheus metrics and Grafana dashboards; structured logs and error tracking.
- Add security testing for auth, authorization bypass, SSRF, DNS rebinding, tenant isolation, upload handling and secrets.
- Perform load, resilience and recovery testing appropriate to MVP.
- Configure TLS, secure cookies/tokens, CORS, headers, rate limits and retention.
- Add deployment runbooks, incident response, rollback and data retention documentation.
- Deploy to a controlled cloud environment.
- Record a demo and publish architecture/limitations documentation.

Deliverable: deployment-ready MVP with tested CI/CD, observability, backups and operational documentation.

Exit gate: release checklist passes, security review has no unresolved critical issue, rollback and recovery are documented and tested.

---

## Cross-phase rules
- Authorization gateway is a hard dependency for every active scanner and scheduled retest.
- Discovery and passive fingerprinting stay separate from active testing.
- Introduce dependencies only in the phase that needs them.
- Build scanner adapters and agent workflows against lab fixtures first.
- Preserve raw evidence and provenance.
- Human approval is required for external disclosure and production code changes.
- Keep all phases testable and demonstrable.
