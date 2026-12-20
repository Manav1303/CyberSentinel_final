# CyberSentinel — Project Master

## 1. Product statement
**CyberSentinel** is an AI-powered website security intelligence and authorized assessment platform. It discovers public website/domain intelligence, manages permission and scope, orchestrates controlled security tools, investigates and correlates findings, recommends technology-specific fixes, and tracks remediation through authorized retesting.

## 2. Two connected but authorization-independent pillars

### A. Website Discovery & Intelligence
- Discover recently registered or newly observed domains from permitted public sources.
- Accept manual website submissions.
- Record domain registration date, first-observed date and estimated launch date separately.
- Estimate launch date only with provenance and confidence; registration date is not proof of launch.
- Collect passive public technology fingerprints.
- Find published security policies, vulnerability disclosure policies and public security contact details.
- Maintain an inventory and intelligence timeline.

### B. Authorized Security Assessment & Remediation
- Register assets and owners/organizations.
- Record proof of permission and define scope.
- Run security tools only after server-side authorization checks.
- Normalize scanner findings, preserve raw evidence and validate results.
- Correlate related findings and prioritize contextual risk.
- Generate evidence-backed reports and framework-specific remediation advice.
- Prepare responsible-disclosure drafts for human approval.
- Track remediation and perform authorized retests.
- Maintain security posture history and closure reports.

**Critical invariant:** discovering a website, finding its security email, or finding a disclosure policy never authorizes active testing.

## 3. Operating modes
1. **Lab Mode:** intentionally vulnerable apps and infrastructure controlled by the project owner (for example, a local OWASP Juice Shop instance).
2. **Authorized Assessment Mode:** external assets only with explicit, documented, current permission and validated scope.

If authorization is absent or invalid, the system remains passive-only.

## 4. Confirmed user decisions
- Hybrid AI: OpenAI API plus local models.
- Testing: own vulnerable lab plus explicitly authorized external websites.
- Discovery: automatic discovery plus user-submitted websites.
- Primary development stack familiarity: FastAPI, React and databases.
- Build incrementally; test each module before integrating the next.

## 5. Product differentiators to preserve
- New Website Intelligence.
- Vulnerability Correlation Engine / Knowledge Graph.
- AI Remediation Engineer with framework-aware recommendations.
- Security Posture Timeline.
- Responsible Disclosure Manager.
- Autonomous Remediation Verification.
- Developer Security Assistant for authorized GitHub repositories: source analysis, insecure pattern detection, explanations, suggested patches, checks and PRs for developer review.
- Continuous authorized monitoring and later enterprise capabilities.

## 6. Product evolution
- **Version 1 — MVP:** authorized website auditor, scope verification, scanner integration, AI finding analysis, remediation recommendations and PDF report.
- **Version 2 — Intelligence:** newly observed domain discovery, public technology intelligence, security policy/contact discovery, prioritization and posture timeline.
- **Version 3 — Autonomous workflows:** multi-agent orchestration, scheduled authorized assessments, disclosure workflow, remediation verification and developer integration.
- **Version 4 — Advanced:** multi-tenant organizations, RBAC, distributed scanning, advanced analytics and enterprise reporting.

## 7. Non-goals for the first release
- Internet-wide active scanning.
- Unverified or unsolicited vulnerability testing.
- Autonomous sending of vulnerability details.
- Autonomous production code changes.
- Training a foundation model from scratch.
- Kubernetes before a demonstrated need.

## 8. Success definition
A user can register an owned/authorized target, prove and define scope, run a controlled assessment, review evidence-backed findings, receive grounded remediation guidance, generate a report, track a fix, and perform an authorized retest. Separately, the user can view passive discovery intelligence without triggering scans.
