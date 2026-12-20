# CyberSentinel — Tool Permissions Matrix

Least-privilege capability matrix governing every CyberSentinel actor, AI agent node, and worker. Any capability not explicitly marked **Allowed** is **Denied by default**.

| Actor / Agent Node | Read Findings & Evidence | Modify Targets / Authorizations | Launch Active Scanners | Access App Secrets / Env | Send External Disclosures | Write Production Code |
|---|---|---|---|---|---|---|
| `analyze_finding` (LangGraph) | Context only (untrusted) | **Denied** | **Denied** | **Denied** | **Denied** | **Denied** |
| `validate_evidence` (LangGraph) | Context only (untrusted) | **Denied** | **Denied** | **Denied** | **Denied** | **Denied** |
| `assess_risk` (LangGraph) | Context only (untrusted) | **Denied** | **Denied** | **Denied** | **Denied** | **Denied** |
| `propose_remediation` (LangGraph) | Context + RAG refs | **Denied** | **Denied** | **Denied** | **Denied** | **Denied** (proposals only) |
| `prepare_report` (LangGraph) | State assembly only | **Denied** | **Denied** | **Denied** | **Denied** | **Denied** |
| `passive-discovery` | N/A | **Denied** (observations only) | **Denied** | **Denied** | **Denied** | **Denied** |
| `zap` / `semgrep` / `trivy` / `gitleaks` | Read target in scope | **Denied** | N/A | **Denied** (minimal OS env) | **Denied** | **Denied** |
| `celery-worker` | Job metadata | **Denied** | **Allowed only after Gate 2 auth check** | Scoped runtime config | **Denied** | **Denied** |
| `human-reviewer` | Allowed (audited) | Allowed (audited, API-gated) | Allowed (via Gate 1 + Gate 2) | **Denied** via UI | **Allowed after explicit Approve → Send** | **Manual review required** |

## Enforcement Points in Code
- **Authorization Gate 1:** `create_scan_job()` (`backend/app/services/scan_service.py`)
- **Authorization Gate 2:** `execute_scan_job()` (`backend/app/services/scan_service.py`)
- **LLM isolation:** `build_investigation_graph()` (`backend/app/agents/workflow.py`) — exposes zero tool bindings
- **Scanner secret isolation:** `_minimal_subprocess_env()` (`backend/app/scanners/base.py`)
- **Disclosure approval gate:** `send_disclosure()` (`backend/app/services/automation_service.py`)
