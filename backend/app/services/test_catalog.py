from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Authorization, AuthorizationStatus, ScopeRule, Target, TargetStatus


@dataclass(frozen=True)
class AttackFamilySpec:
    id: str
    name: str
    tier: str  # "A" | "B" | "C" | "D" | "E"
    tier_label: str
    cwe_id: str | None
    scanner_adapter: str | None
    required_test_type: str
    auto_eligible: bool
    requires_test_accounts: bool = False
    requires_sandbox: bool = False
    description: str = ""


MVP_ATTACK_FAMILIES: tuple[AttackFamilySpec, ...] = (
    AttackFamilySpec(
        "security_headers",
        "Security Header Misconfiguration",
        "A",
        "Passive / Low-Impact",
        "CWE-693",
        "passive_http",
        "web_passive",
        True,
        description="Missing CSP, HSTS, X-Content-Type-Options, X-Frame-Options, Referrer-Policy.",
    ),
    AttackFamilySpec(
        "info_disclosure",
        "Information Disclosure",
        "A",
        "Passive / Low-Impact",
        "CWE-200",
        "passive_http",
        "web_passive",
        True,
        description="Server banners, X-Powered-By, verbose errors, exposed metadata/docs.",
    ),
    AttackFamilySpec(
        "tls_misconfig",
        "TLS Misconfiguration",
        "A",
        "Passive / Low-Impact",
        "CWE-295",
        "passive_http",
        "web_passive",
        True,
        description="TLS configuration, certificate validity, HTTPS enforcement checks.",
    ),
    AttackFamilySpec(
        "port_service_inventory",
        "Authorized Port & Service Inventory",
        "A",
        "Passive / Low-Impact",
        "CWE-200",
        "nmap",
        "nmap_safe",
        True,
        description="Single-host top-100 service discovery via safe Nmap profile.",
    ),
    AttackFamilySpec(
        "dependency_vulns",
        "Dependency Vulnerabilities",
        "A",
        "Passive / Low-Impact",
        "CWE-1395",
        "trivy",
        "sca",
        True,
        description="Known CVEs in packages, dependencies, and container images.",
    ),
    AttackFamilySpec(
        "exposed_secrets",
        "Exposed Secrets",
        "A",
        "Passive / Low-Impact",
        "CWE-798",
        "gitleaks",
        "secrets",
        True,
        description="Hardcoded API keys, tokens, and credentials in authorized repos (redacted).",
    ),
    AttackFamilySpec(
        "cors_misconfig",
        "CORS Misconfiguration",
        "B",
        "Safe Active",
        "CWE-942",
        "passive_http",
        "web_passive",
        True,
        description="Wildcard or overly permissive Access-Control-Allow-Origin headers.",
    ),
    AttackFamilySpec(
        "sql_injection",
        "SQL Injection Indicators",
        "B",
        "Safe Active",
        "CWE-89",
        "semgrep",
        "sast",
        True,
        description="Bounded, non-destructive SQLi indicators (SAST & safe baseline).",
    ),
    AttackFamilySpec(
        "xss",
        "Cross-Site Scripting (XSS)",
        "B",
        "Safe Active",
        "CWE-79",
        "zap",
        "zap_baseline",
        True,
        description="Reflected/DOM XSS indicators using harmless markers.",
    ),
    AttackFamilySpec(
        "csrf",
        "Cross-Site Request Forgery (CSRF)",
        "B",
        "Safe Active",
        "CWE-352",
        "zap",
        "zap_baseline",
        True,
        description="Missing anti-CSRF tokens and unsafe SameSite cookie attributes.",
    ),
    AttackFamilySpec(
        "open_redirect",
        "Open Redirect",
        "B",
        "Safe Active",
        "CWE-601",
        "zap",
        "zap_baseline",
        True,
        description="Unsafe redirect handling leaving approved host scope.",
    ),
    AttackFamilySpec(
        "path_traversal",
        "Path Traversal",
        "B",
        "Safe Active",
        "CWE-22",
        "semgrep",
        "sast",
        True,
        description="Safe, non-sensitive path handling indicators.",
    ),
    AttackFamilySpec(
        "lfi",
        "Local File Inclusion (LFI)",
        "B",
        "Safe Active",
        "CWE-98",
        "semgrep",
        "sast",
        True,
        description="LFI indicators without reading sensitive files.",
    ),
    AttackFamilySpec(
        "xxe",
        "XML External Entity (XXE)",
        "B",
        "Safe Active",
        "CWE-611",
        "semgrep",
        "sast",
        True,
        description="DTD/ENTITY parsing weakness indicators.",
    ),
    AttackFamilySpec(
        "api_security",
        "API Security Vulnerabilities",
        "B",
        "Safe Active",
        "CWE-284",
        "zap",
        "zap_baseline",
        True,
        description="API schema, exposure, and configuration checks.",
    ),
    AttackFamilySpec(
        "graphql_security",
        "GraphQL Security",
        "B",
        "Safe Active",
        "CWE-200",
        "zap",
        "zap_baseline",
        True,
        description="Introspection exposure and query-limit checks where permitted.",
    ),
    AttackFamilySpec(
        "websocket_security",
        "WebSocket Security",
        "B",
        "Safe Active",
        "CWE-346",
        "zap",
        "zap_baseline",
        True,
        description="Origin validation and auth checks on WebSocket endpoints.",
    ),
    AttackFamilySpec(
        "rate_limiting",
        "Rate Limiting",
        "B",
        "Safe Active",
        "CWE-770",
        "zap",
        "zap_baseline",
        True,
        description="Low-impact rate-limit behavior checks inside approved request budget.",
    ),
    AttackFamilySpec(
        "auth_session",
        "Authentication & Session Weaknesses",
        "B",
        "Safe Active",
        "CWE-384",
        "passive_http",
        "web_passive",
        True,
        description="Cookie flags (HttpOnly, Secure, SameSite) and session config checks.",
    ),
    AttackFamilySpec(
        "jwt_weaknesses",
        "JWT Weaknesses",
        "B",
        "Safe Active",
        "CWE-347",
        "semgrep",
        "sast",
        True,
        description="Algorithm, signature, and claim validation checks using test tokens.",
    ),
    AttackFamilySpec(
        "ssrf",
        "Server-Side Request Forgery (SSRF)",
        "D",
        "Restricted Impact",
        "CWE-918",
        "semgrep",
        "sast",
        False,
        requires_sandbox=True,
        description="Static indicators / controlled callback only; never hit internal metadata.",
    ),
    AttackFamilySpec(
        "file_upload",
        "File Upload Vulnerabilities",
        "C",
        "Requires Test Account / Sandbox",
        "CWE-434",
        "semgrep",
        "sast",
        False,
        requires_sandbox=True,
        description="Inert test files only; never upload executable payloads to production.",
    ),
    AttackFamilySpec(
        "idor_bola",
        "IDOR / BOLA",
        "C",
        "Requires Test Account / Sandbox",
        "CWE-639",
        None,
        "authz_test",
        False,
        requires_test_accounts=True,
        description="Requires two or more designated test accounts and known test objects.",
    ),
    AttackFamilySpec(
        "broken_access_control",
        "Broken Access Control",
        "C",
        "Requires Test Account / Sandbox",
        "CWE-284",
        None,
        "authz_test",
        False,
        requires_test_accounts=True,
        description="Horizontal/vertical privilege checks using controlled test roles.",
    ),
    AttackFamilySpec(
        "cloud_misconfig",
        "Cloud Misconfiguration",
        "C",
        "Requires Test Account / Sandbox",
        "CWE-16",
        "trivy",
        "iac",
        False,
        requires_sandbox=True,
        description="IaC/container/cloud config checks with authorized read-only access.",
    ),
    AttackFamilySpec(
        "business_logic",
        "Business Logic Vulnerabilities",
        "E",
        "Human-Dependent / Sandbox",
        "CWE-840",
        None,
        "manual",
        False,
        requires_test_accounts=True,
        requires_sandbox=True,
        description="Requires business-owner context and sandbox transactions.",
    ),
    AttackFamilySpec(
        "weak_cryptography",
        "Weak Cryptography & Hashing",
        "A",
        "Passive / Low-Impact",
        "CWE-327",
        "semgrep",
        "sast",
        True,
        description="Obsolete ciphers, weak password hashing, predictable randomness.",
    ),
    AttackFamilySpec(
        "container_security",
        "Container Image Vulnerabilities",
        "A",
        "Passive / Low-Impact",
        "CWE-1395",
        "trivy",
        "container",
        True,
        description="Vulnerable OS packages and misconfigurations in container images.",
    ),
    AttackFamilySpec(
        "ssti",
        "Server-Side Template Injection (SSTI)",
        "B",
        "Safe Active",
        "CWE-1336",
        "zap",
        "zap_baseline",
        True,
        description="SSTI indicators using harmless expressions.",
    ),
    AttackFamilySpec(
        "nosql_ldap_xpath_injection",
        "NoSQL / LDAP / XPath Injection Indicators",
        "B",
        "Safe Active",
        "CWE-943",
        "semgrep",
        "sast",
        True,
        description="Non-destructive NoSQL, LDAP, and XPath query injection indicators.",
    ),
    AttackFamilySpec(
        "crlf_header_injection",
        "CRLF & HTTP Header Injection",
        "B",
        "Safe Active",
        "CWE-93",
        "zap",
        "zap_baseline",
        True,
        description="Response splitting and unsafe header injection indicators.",
    ),
    AttackFamilySpec(
        "mass_assignment",
        "Mass Assignment / BFLA",
        "C",
        "Requires Test Account / Sandbox",
        "CWE-915",
        None,
        "authz_test",
        False,
        requires_test_accounts=True,
        description="Protected field modification and function-level auth checks with test roles.",
    ),
    AttackFamilySpec(
        "command_injection",
        "OS Command Injection Indicators",
        "D",
        "Restricted Impact",
        "CWE-78",
        "semgrep",
        "sast",
        False,
        requires_sandbox=True,
        description="Static/safe indicators only; never execute arbitrary shell commands.",
    ),
    AttackFamilySpec(
        "insecure_deserialization",
        "Insecure Deserialization Indicators",
        "D",
        "Restricted Impact",
        "CWE-502",
        "semgrep",
        "sast",
        False,
        requires_sandbox=True,
        description="Unsafe deserialization indicators using non-executable data only.",
    ),
)


def build_test_plan(
    db: Session,
    *,
    target_id: str,
    has_test_accounts: bool = False,
    is_sandbox: bool = False,
) -> dict[str, object]:
    """Classify each MVP attack family as 'eligible' or 'skipped' with explicit reason."""
    target = db.get(Target, target_id)
    if target is None:
        raise ValueError("Target not found.")

    allowed_test_types: set[str] = set()
    auth_active = False

    if target.status == TargetStatus.AUTHORIZED:
        auth = db.scalar(
            select(Authorization)
            .where(
                Authorization.target_id == target.id,
                Authorization.status == AuthorizationStatus.ACTIVE,
            )
            .order_by(Authorization.created_at.desc())
        )
        if auth is not None:
            auth_active = True
            rules = list(
                db.scalars(select(ScopeRule).where(ScopeRule.authorization_id == auth.id)).all()
            )
            for rule in rules:
                allowed_test_types.update(t.lower() for t in (rule.allowed_test_types or []))

    eligible: list[dict[str, object]] = []
    skipped: list[dict[str, object]] = []

    for spec in MVP_ATTACK_FAMILIES:
        reason: str | None = None
        if not auth_active:
            reason = f"Target status '{target.status.value}' has no active authorization."
        elif spec.tier == "E":
            reason = "Human-dependent check; not eligible for unattended automation."
        elif spec.tier == "D" and not is_sandbox:
            reason = "Restricted-impact check; requires explicit sandbox environment."
        elif spec.requires_test_accounts and not has_test_accounts:
            reason = "Requires designated test accounts before running."
        elif spec.requires_sandbox and not is_sandbox:
            reason = "Requires non-production sandbox environment."
        elif spec.required_test_type.lower() not in allowed_test_types:
            reason = f"Test type '{spec.required_test_type}' not in authorization scope_rules."

        entry = {
            "id": spec.id,
            "name": spec.name,
            "tier": spec.tier,
            "tier_label": spec.tier_label,
            "cwe_id": spec.cwe_id,
            "scanner_adapter": spec.scanner_adapter,
            "required_test_type": spec.required_test_type,
        }
        if reason is None:
            eligible.append(entry)
        else:
            skipped.append({**entry, "reason": reason})

    return {
        "target_id": target.id,
        "canonical_url": target.canonical_url,
        "target_status": target.status.value,
        "authorization_active": auth_active,
        "eligible_count": len(eligible),
        "skipped_count": len(skipped),
        "eligible_tests": eligible,
        "skipped_tests": skipped,
    }
