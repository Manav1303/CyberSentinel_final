# CyberSentinel — Threat Model (Phase 0 Baseline)

This document establishes the initial threat model for CyberSentinel, grounded in `docs/PROJECT_MASTER.md`, `docs/ARCHITECTURE.md`, and `docs/SECURITY_GUARDRAILS.md`.

## 1. Trust Boundaries
1. **Untrusted External World:** Public discovery sources, target websites, target HTTP responses/redirects, target DNS records, scanned source repositories, and scanner raw outputs.
2. **Control Plane (API & Authorization Gateway):** FastAPI backend, PostgreSQL transactional database, and server-side authorization/scope decision engine.
3. **Execution Plane (Isolated Scanners):** Ephemeral, least-privilege containers (OWASP ZAP, Semgrep, Trivy, Gitleaks) with restricted egress and no access to application secrets or host Docker sockets.
4. **AI / Workflow Plane:** LangGraph workflows and LLM providers (OpenAI API / Ollama) operating strictly on untrusted data with read-only or bounded tool interfaces.
5. **Human Approval Boundary:** External disclosure sending, production code changes, and authorization verification require explicit human approval.

## 2. Key Threats & Mitigations

| Threat ID | Threat | Impact | Mitigation / Invariant |
|---|---|---|---|
| **TM-01** | **Unauthorized / Out-of-Scope Scanning** | Legal/ethical violation; scanning third-party or arbitrary public targets. | Server-side authorization & scope check at job creation **and** immediately before execution. Deny by default. Passive discovery never grants scan permission. |
| **TM-02** | **SSRF, DNS Rebinding & Redirect-to-Private** | Scanning internal networks, loopback, link-local, or cloud metadata (`169.254.169.254`). | Canonicalize hostnames, resolve DNS and validate every destination IP before connection and on redirects; block private/loopback/link-local/multicast/reserved ranges except explicit isolated Lab Mode allowlist. |
| **TM-03** | **Prompt Injection via Untrusted Content** | Target HTML, repo files, or scanner output tricks LLM into expanding scope, forging findings, or triggering tools. | Treat all target/scanner/retrieved content as untrusted data. LLMs cannot grant authorization, alter scope, launch unrestricted tools, or send disclosures. |
| **TM-04** | **Scanner Escape / Secret Exfiltration** | Compromised scanner reads app secrets, DB credentials, or host filesystem. | Dedicated isolated containers, least privilege, read-only mounts where possible, CPU/memory/timeout limits, no host Docker socket, no app secrets injected. |
| **TM-05** | **Hallucinated or Fabricated Evidence** | AI reports false vulnerabilities or claims fixes without proof. | Preserve immutable raw scanner output with hashes/provenance; separate observed evidence from AI inference; require provenance for claims. |
| **TM-06** | **Unsolicited Disclosure / Mass Mailing** | Autonomous sending of vulnerability details to wrong or unverified recipients. | Disclosures are draft-only until a human explicitly approves recipient, content, and send action. |
| **TM-07** | **Multi-Tenant / Evidence Data Leakage** | Unauthorized user views sensitive findings, authorization docs, or reports. | Tenant-aware access control, encrypted evidence at rest/in transit, redacted logs, and audit logging on access/exports/policy changes. |

## 3. Operating Mode Boundaries
- **Lab Mode:** Restricted to explicitly allowlisted local/isolated vulnerable targets controlled by the project owner (baseline target: **OWASP Juice Shop**).
- **Authorized Assessment Mode:** Requires documented, current, verified permission with explicit target scope, permitted test types, rate/concurrency limits, and expiry timestamp.
- **Passive-Only Default:** Any target without valid, active authorization remains passive-only.
