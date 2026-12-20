# Phase 6 — Website Intelligence & Automation

**Objective:** combine passive discovery with controlled operational automation.

Passive discovery:
- RDAP registration observations.
- Certificate Transparency and other permitted public sources.
- Manual URL/domain submission.
- First-seen and registered dates stored separately.
- Launch-date estimate only with source provenance and confidence.
- Passive technology fingerprinting.
- Published security policy and public contact discovery.
- Deduplication and observation history.
- No automatic active scan trigger.

Automation:
- Celery workers and Redis broker.
- Scheduled jobs with authorization revalidation at execution.
- PDF executive and technical reports.
- Responsible-disclosure email drafts with human approval before sending.
- Delivery/acknowledgement/remediation tracking.
- Authorized retest scheduling and closure reports.
- Security posture timeline snapshots.

Deliverable: passive intelligence pipeline and audited reporting/remediation lifecycle.

Exit: discovery never scans; expired authorization blocks queued work; disclosure is approval-gated.
