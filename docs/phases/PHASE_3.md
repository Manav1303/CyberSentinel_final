# Phase 3 — Security Scanner Integration

**Objective:** controlled, reproducible scanning in the lab first.

Tasks:
1. Define common scanner adapter contract.
2. Integrate OWASP ZAP against the isolated owner-controlled lab.
3. Integrate Semgrep for authorized source code.
4. Integrate Trivy for applicable images/dependencies/IaC.
5. Integrate Gitleaks for authorized repositories.
6. Consider Nuclei later with reviewed safe templates and strict target constraints.
7. Parse outputs into normalized finding schema.
8. Persist scan jobs, scanner versions, raw evidence references and findings.
9. Isolate scanner containers and restrict egress/resources.
10. Test with fixtures and known vulnerable lab cases.

Deliverable: authorized lab assessment produces normalized findings.

Exit: authorization rechecked immediately before scanner launch; no public arbitrary target scanning.
