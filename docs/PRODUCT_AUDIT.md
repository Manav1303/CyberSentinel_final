# CyberSentinel product audit | 25 December 2026

[Product scope](PROJECT_MASTER.md) · [Original criteria](ACCEPTANCE_CRITERIA.md)

The first milestone is a single-user demonstration. A reviewer should be able to open an owned asset, see its permission record, inspect supplied evidence, understand a proposed fix and export a complete report. Keep V2 as the evaluation baseline. The independent-v3 scores (V2 62/64, V6 48/64) measure synthetic responses only. Pause further prompt variants.

## Work order on main

1. Fix PDF completeness in backend/app/services/report_service.py. First add a regression in backend/tests/test_automation.py using 30 synthetic findings, long locations and Unicode. Extract text across pages and assert every ID appears once, including the last, with intact locations, safe evidence summaries and limitations. Current caps are 25 findings, 52 lines and 96 characters per line. Check page breaks visually too.
2. Verify the single-user workflow with synthetic records. Confirm health, database migration and dashboard connectivity, then compare saved records with the exported report after refresh. Confirm an unavailable API shows an error. Record the commit and result.
3. Check reference provenance in the application with a mock provider. Separate evidence from background, display confidence and flag missing support for human review. Keep reviewed material offline.
4. Verify status history from review through closure. Keep disclosure manual. Require identity and role enforcement before shared access.
5. Reproduce setup from a clean checkout, check hosted CI including report tests, rehearse restore and confirm monitoring before release.

## Evidence and limits

20 evidenced, 21 partial, 1 gap, 10 unverified across 52 criteria. This counts evidence, not percent complete. Evidenced means direct support in documentation, implementation or tests. Partial means only some conditions or earlier runtime evidence. Gap means a known missing capability. Unverified means no conclusion. Original checkboxes remain unchanged.

Focused rerun in the working directory on 25 December: 37 backend tests passed with two warnings (health, automation, intelligence, agents, offline_eval, cloud_eval), 13 frontend report tests passed and TypeScript passed with --noEmit. Other test references below are source inspection only. No live model calls, external assessments or deployment verification. Local services were unreachable when sampled.

| Phase | Criterion | Status | Basis or remaining check |
|---|---|---|---|
| 0 | Product boundary and two-pillar model documented. | Evidenced | PROJECT_MASTER defines both pillars. |
| 0 | Confirmed decisions and non-goals recorded. | Evidenced | PROJECT_MASTER records decisions and exclusions. |
| 0 | Threat model and authorization invariants reviewed. | Unverified | THREAT_MODEL exists. Review sign-off missing. |
| 0 | MVP scope and phase backlog approved. | Unverified | Backlog exists. Approval unconfirmed. |
| 1 | Frontend starts and renders. | Partial | Earlier dashboard check passed. Port 5173 unreachable this review. |
| 1 | FastAPI starts with health endpoint. | Partial | Health tests pass. Port 8000 unreachable this review. |
| 1 | PostgreSQL starts and API connects. | Partial | Prior connection recorded. Current database connection unconfirmed. |
| 1 | Alembic migration can be applied. | Partial | Prior head 0006 recorded. Fresh application unverified. |
| 1 | Frontend can call backend. | Partial | Earlier dashboard reads succeeded. Current browser connection unverified. |
| 1 | Docker Compose and setup instructions work from a clean checkout. | Unverified | No clean installation reproduced. |
| 1 | `.env` and credentials are not committed. | Partial | Local .env excluded in publication checkout. History unverified. |
| 2 | User can create/list/view targets. | Partial | Target API and UI present. Full round trip unverified. |
| 2 | Lab and external authorized modes are distinct. | Evidenced | test_authorization.py covers separate mode policies. |
| 2 | Authorization evidence and scope are stored. | Evidenced | Authorization records include scope and evidence in the API. |
| 2 | Missing/expired/revoked/out-of-scope authorization is denied. | Evidenced | test_authorization.py covers denial conditions. |
| 2 | Scope and authorization decisions are audited. | Evidenced | test_authorization.py checks audit records for denials. |
| 2 | Discovery-only targets cannot start active scans. | Evidenced | Passive default and denial covered by authorization tests. |
| 3 | Scanner adapter runs against isolated lab target. | Unverified | Active operations outside review. |
| 3 | Scanner job is blocked without valid authorization. | Unverified | Job-level enforcement not evaluated here. |
| 3 | Results normalize to common schema. | Unverified | Normalization not verified against fixtures. |
| 3 | Raw evidence/provenance is retained securely. | Unverified | Evidence storage protections unverified. |
| 3 | Timeouts, limits, cancellation and errors work. | Unverified | Lifecycle behavior unverified. |
| 4 | LangGraph workflow runs on fixture/lab findings. | Evidenced | test_agents.py exercises fixture workflow. |
| 4 | Model provider is configurable (OpenAI/local). | Evidenced | agents/providers.py includes OpenAI and Ollama adapters. Connectivity untested. |
| 4 | Agents cannot modify authorization or launch unrestricted tools. | Partial | Workflow has bounded stages. Privilege isolation unverified. |
| 4 | AI output distinguishes evidence from inference. | Evidenced | Fixture tests distinguish inference and evidence. |
| 4 | Agent runs and failures are traceable. | Evidenced | Agent tests cover failures and traces. |
| 5 | Knowledge ingestion stores source provenance. | Evidenced | test_intelligence.py covers source attribution. |
| 5 | Retrieval supplies references to analysis. | Partial | offline_eval.py supplies references. agent_service.py lacks equivalent wiring into workflow.py. |
| 5 | Correlation links are explainable. | Evidenced | correlation_service.py records framework mappings and confidence factors. |
| 5 | Risk factors and confidence are visible. | Partial | Confidence computed but missing in App.tsx display. |
| 5 | Remediation recommendations are framework-aware and grounded. | Partial | Framework mapping exists. Live grounding unverified. |
| 5 | Evaluation dataset and quality metrics exist. | Evidenced | agent_cases.json and offline evaluation metrics exist. |
| 6 | Passive discovery supports manual and automatic source ingestion. | Partial | Manual path present. Automatic ingestion unverified. |
| 6 | Dates are stored separately with provenance/confidence. | Evidenced | automation_service.py separates dates and records confidence and source. |
| 6 | Discovery does not launch scans. | Evidenced | Automation fixture confirms no jobs created on ingestion. |
| 6 | Scheduled assessment revalidates authorization at execution. | Unverified | Execution-time checks unverified. |
| 6 | PDF report contains evidence and limitations. | Partial | report_service.py includes limitations but truncates content and lacks full evidence context. |
| 6 | Disclosure is draft-only until explicit human approval. | Evidenced | Automation tests block unapproved send. Mark Sent records manual action only. |
| 6 | Retest and closure workflow is auditable. | Partial | Retest route exists. No verified closure history. |
| 7 | Dashboard displays real backend data. | Partial | App.tsx reads API data. Previous success only. |
| 7 | Inventory, target detail, authorization, findings, reports and timelines work. | Partial | Core views present. Timeline coverage incomplete. |
| 7 | Permission-denied, loading, empty and error states are implemented. | Partial | Degraded state exists. Full state matrix unverified. |
| 7 | Sensitive evidence is role-protected. | Gap | No enforced user roles for evidence. Keep single-user only. |
| 7 | No fake/mock success path is exposed as production functionality. | Unverified | No complete review of success messages against persisted records. |
| 8 | CI runs lint, type checks and automated tests. | Partial | CI workflow configured. Latest hosted result and explicit report suite coverage unverified. |
| 8 | Images and secrets handling are hardened. | Partial | Container checks configured. Deployed settings unverified. |
| 8 | Backup/restore and migration runbooks exist. | Evidenced | RUNBOOK_OPERATIONS documents recovery and migrations. |
| 8 | Metrics, logs and alerts are available. | Partial | Metrics endpoint and Prometheus config present. Alert delivery unverified. |
| 8 | Security tests cover authorization bypass and SSRF-related cases. | Evidenced | test_authorization.py includes scope and destination policy cases. |
| 8 | Deployment, rollback and incident procedures are documented. | Evidenced | RUNBOOK_OPERATIONS covers deployment and incident response. |
| 8 | Release checklist and demo are complete. | Partial | RELEASE_CHECKLIST still has open items. Demo unverified. |
