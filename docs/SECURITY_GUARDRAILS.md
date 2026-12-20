# CyberSentinel — Security Guardrails

## Authorization
- Passive discovery is not authorization.
- Require explicit permission, verified authority, scope, allowed test types, limits and expiry for external active testing.
- Enforce policy server-side at job creation and again immediately before execution.
- Deny missing, ambiguous, expired, revoked or out-of-scope requests.
- Publicly listed email addresses or disclosure policies do not imply consent to test.

## Target safety
- Validate canonical hostnames, redirects, DNS answers and every resolved destination.
- Defend against SSRF, DNS rebinding and redirect-to-private-network behavior.
- Deny private, loopback, link-local, multicast, reserved and cloud metadata ranges except tightly isolated, explicit lab allowlists.
- Apply per-target request, concurrency, bandwidth, timeout and duration limits.
- Use safe scanner profiles and stop/cancel controls.

## Execution isolation
- Run scanners in dedicated containers or sandboxes.
- Least privilege, read-only mounts where possible, restricted egress, CPU/memory limits and no host Docker socket.
- Do not expose app secrets or unrestricted database credentials to scanners or agents.
- Keep scanner adapters deterministic and auditable.

## AI and workflow safety
- Treat web pages, source code, scanner output and retrieved documents as untrusted input.
- Prevent prompt injection from changing scope, policies or tool permissions.
- LLMs cannot grant authorization, alter scope, fabricate evidence or independently send disclosures.
- Require provenance for claims and label uncertainty.
- Limit model tools to the minimum permissions required.

## Disclosure and remediation
- Draft first; a human approves recipient and content before sending.
- Do not mass-email arbitrary contacts or expose sensitive exploit details unnecessarily.
- Generated patches are proposals. Run tests and security checks in staging; obtain developer approval before merge/deploy.
- Retest only under valid authorization.

## Data protection
- Encrypt sensitive evidence at rest and in transit.
- Apply tenant-aware access control and least privilege.
- Redact secrets and personal data from logs.
- Define retention/deletion policies for evidence, reports and authorization documents.
- Audit access, policy changes, scans, exports and disclosure actions.
