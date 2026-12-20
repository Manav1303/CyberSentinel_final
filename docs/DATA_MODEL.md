# CyberSentinel — Proposed Data Model

Core entities (initially relational in PostgreSQL):

| Entity | Purpose / key fields |
|---|---|
| users | identity, email, status |
| organizations | tenant/customer boundary |
| memberships / roles | user-to-organization roles and permissions |
| targets | canonical URL/domain, owner, mode, status |
| discovery_sources | source name, terms/limits, source metadata |
| domain_observations | domain, observed_at, first_seen_at, registered_at, launch_estimate, confidence, provenance |
| technology_fingerprints | target, technology, version/confidence, observed_at, evidence source |
| security_policies | target, policy URL, policy type, observed_at |
| security_contacts | target, public contact channel, source, verification status |
| authorizations | target, authority evidence, status, valid_from, expires_at, verified_by |
| scope_rules | allowed hosts/paths/test types, exclusions, rate/concurrency limits |
| scan_jobs | target, authorization, scanner profile, state, timestamps |
| findings | normalized title, description, severity, confidence, CWE/CVE mapping, status |
| evidence | finding, protected object reference, hash, source, captured_at |
| vulnerability_relations | finding-to-finding/technology/dependency/CWE/CVE relationships |
| remediations | finding, recommendation, references, proposed patch, review state |
| reports | assessment, report type, version, storage reference |
| disclosures | report/finding, recipient, approval state, delivery status |
| remediation_tracking | finding, owner, status, due date, retest state |
| audit_logs | actor, action, resource, timestamp, metadata |
| agent_runs | workflow, agent, model, status, inputs/outputs references, cost/latency |

## Important invariants
- Every active `scan_job` references a valid authorization and scope decision.
- Recheck authorization at execution time; a previously approved job can become invalid.
- A target may exist in passive-only state without authorization.
- `registered_at`, `first_seen_at` and `launch_estimate` are separate fields with separate provenance.
- Store confidence and source for inferred values.
- Keep raw scanner output immutable or versioned; normalized findings can evolve.
- Evidence access is permission-controlled and audited.
- Tenant ownership must be enforced in every query and API route.
- Use migrations for schema changes; exact columns and constraints are finalized during implementation.
