# CyberSentinel — Phase Exit Criteria

## Phase 0
- [ ] Product boundary and two-pillar model documented.
- [ ] Confirmed decisions and non-goals recorded.
- [ ] Threat model and authorization invariants reviewed.
- [ ] MVP scope and phase backlog approved.

## Phase 1
- [ ] Frontend starts and renders.
- [ ] FastAPI starts with health endpoint.
- [ ] PostgreSQL starts and API connects.
- [ ] Alembic migration can be applied.
- [ ] Frontend can call backend.
- [ ] Docker Compose and setup instructions work from a clean checkout.
- [ ] `.env` and credentials are not committed.

## Phase 2
- [ ] User can create/list/view targets.
- [ ] Lab and external authorized modes are distinct.
- [ ] Authorization evidence and scope are stored.
- [ ] Missing/expired/revoked/out-of-scope authorization is denied.
- [ ] Scope and authorization decisions are audited.
- [ ] Discovery-only targets cannot start active scans.

## Phase 3
- [ ] Scanner adapter runs against isolated lab target.
- [ ] Scanner job is blocked without valid authorization.
- [ ] Results normalize to common schema.
- [ ] Raw evidence/provenance is retained securely.
- [ ] Timeouts, limits, cancellation and errors work.

## Phase 4
- [ ] LangGraph workflow runs on fixture/lab findings.
- [ ] Model provider is configurable (OpenAI/local).
- [ ] Agents cannot modify authorization or launch unrestricted tools.
- [ ] AI output distinguishes evidence from inference.
- [ ] Agent runs and failures are traceable.

## Phase 5
- [ ] Knowledge ingestion stores source provenance.
- [ ] Retrieval supplies references to analysis.
- [ ] Correlation links are explainable.
- [ ] Risk factors and confidence are visible.
- [ ] Remediation recommendations are framework-aware and grounded.
- [ ] Evaluation dataset and quality metrics exist.

## Phase 6
- [ ] Passive discovery supports manual and automatic source ingestion.
- [ ] Dates are stored separately with provenance/confidence.
- [ ] Discovery does not launch scans.
- [ ] Scheduled assessment revalidates authorization at execution.
- [ ] PDF report contains evidence and limitations.
- [ ] Disclosure is draft-only until explicit human approval.
- [ ] Retest and closure workflow is auditable.

## Phase 7
- [ ] Dashboard displays real backend data.
- [ ] Inventory, target detail, authorization, findings, reports and timelines work.
- [ ] Permission-denied, loading, empty and error states are implemented.
- [ ] Sensitive evidence is role-protected.
- [ ] No fake/mock success path is exposed as production functionality.

## Phase 8
- [ ] CI runs lint, type checks and automated tests.
- [ ] Images and secrets handling are hardened.
- [ ] Backup/restore and migration runbooks exist.
- [ ] Metrics, logs and alerts are available.
- [ ] Security tests cover authorization bypass and SSRF-related cases.
- [ ] Deployment, rollback and incident procedures are documented.
- [ ] Release checklist and demo are complete.
