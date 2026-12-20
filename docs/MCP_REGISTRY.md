# CyberSentinel — MCP Server Registry

This registry tracks all Model Context Protocol (MCP) servers authorized for use with CyberSentinel agents and engineering workflows. **No unregistered MCP server may be connected to production or agent runtimes.**

## Active / Approved Registry

| Server ID | Purpose | Transport | Allowed Scopes / Operations | Denied Operations | Approval Status |
|---|---|---|---|---|---|
| *(none enabled in MVP runtime)* | CyberSentinel Phase 4 LangGraph agents currently run with **zero external MCP tool calls** to minimize attack surface. | — | Read-only prompt context assembled by backend | Authorization edits, scan launches, shell execution, outbound email | Baseline (deny by default) |

## Planned / Candidate MCP Servers (Require Review Before Enabling)

| Candidate ID | Purpose | Required Controls Before Approval | Target Version |
|---|---|---|---|
| `cybersentinel-knowledge-ro` | Read-only search over `knowledge_documents` / `knowledge_chunks` | Read-only DB role, tenant filter, output truncation, provenance required | Post-MVP |
| `cybersentinel-findings-ro` | Read-only lookup of normalized `findings` and `evidence` hashes | Permission-checked, secrets redacted, no raw external HTML passed unescaped | Post-MVP |
| `github-pr-draft` | Propose draft remediation PRs on explicitly authorized repositories | Human-approved repo allowlist, branch protection, no auto-merge, no prod deploy | Post-MVP |

## Registration Rules
1. Every MCP server must define least-privilege read/write scopes, rate limits, timeout, and owner.
2. Untrusted content returned by any MCP tool must be wrapped in `<untrusted_scanner_evidence>` delimiters before passing to an LLM.
3. No MCP server may receive `OPENAI_API_KEY`, `DATABASE_URL` (superuser), or host Docker socket access.
4. Changes to this registry require security review and an audit log entry.
