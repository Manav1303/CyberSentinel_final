import json

import httpx

from app.models.entities import FindingSeverity
from app.scanners.base import (
    MAX_RAW_OUTPUT_BYTES,
    NormalizedFinding,
    ScannerAdapter,
    ScannerExecutionError,
    ScannerExecutionResult,
)

_SECURITY_HEADERS: tuple[tuple[str, str, FindingSeverity, str], ...] = (
    (
        "content-security-policy",
        "Missing Content-Security-Policy Header",
        FindingSeverity.MEDIUM,
        "Define a strict Content-Security-Policy header to mitigate XSS and data injection.",
    ),
    (
        "x-content-type-options",
        "Missing X-Content-Type-Options Header",
        FindingSeverity.LOW,
        "Set `X-Content-Type-Options: nosniff` on all HTTP responses.",
    ),
    (
        "x-frame-options",
        "Missing X-Frame-Options Header",
        FindingSeverity.LOW,
        "Set `X-Frame-Options: DENY` (or CSP `frame-ancestors`) to prevent clickjacking.",
    ),
    (
        "referrer-policy",
        "Missing Referrer-Policy Header",
        FindingSeverity.LOW,
        "Set `Referrer-Policy: strict-origin-when-cross-origin` or `no-referrer`.",
    ),
    (
        "permissions-policy",
        "Missing Permissions-Policy Header",
        FindingSeverity.INFO,
        "Restrict browser features via `Permissions-Policy`.",
    ),
)


class PassiveHttpAdapter(ScannerAdapter):
    """Built-in safe passive HTTP configuration checker (zero external binaries required).

    Performs a single read-only GET request (redirects disabled so redirect targets
    cannot bypass scope) and inspects headers, cookies, CORS, and server banners.
    """

    name = "passive_http"
    supported_test_types = ("web_passive", "headers_check")
    default_timeout_seconds = 15

    def is_available(self) -> bool:
        return True

    def build_command(
        self, target_url: str, profile: str, *, max_requests_per_minute: int
    ) -> list[str]:
        return ["builtin:passive_http", target_url]

    def parse_output(self, raw_json: str) -> list[NormalizedFinding]:
        data = json.loads(raw_json)
        url = str(data.get("url", ""))
        headers = {str(k).lower(): str(v) for k, v in (data.get("headers") or {}).items()}
        set_cookies = [str(c) for c in (data.get("set_cookies") or [])]
        findings: list[NormalizedFinding] = []

        for header_name, title, severity, hint in _SECURITY_HEADERS:
            if header_name not in headers:
                findings.append(
                    NormalizedFinding(
                        scanner_name=self.name,
                        rule_id=f"passive-missing-{header_name}",
                        title=title,
                        description=f"Response from {url} did not include '{header_name}'.",
                        severity=severity,
                        confidence="high",
                        location=url[:1024],
                        cwe_id="CWE-693",
                        remediation_hint=hint,
                    )
                )

        if url.lower().startswith("https://") and "strict-transport-security" not in headers:
            findings.append(
                NormalizedFinding(
                    scanner_name=self.name,
                    rule_id="passive-missing-hsts",
                    title="Missing Strict-Transport-Security (HSTS) Header",
                    description=f"HTTPS response from {url} omitted HSTS.",
                    severity=FindingSeverity.MEDIUM,
                    confidence="high",
                    location=url[:1024],
                    cwe_id="CWE-319",
                    remediation_hint=(
                        "Add `Strict-Transport-Security: max-age=31536000; includeSubDomains`."
                    ),
                )
            )

        for banner_header in ("server", "x-powered-by"):
            if banner_header in headers and headers[banner_header].strip():
                findings.append(
                    NormalizedFinding(
                        scanner_name=self.name,
                        rule_id=f"passive-banner-{banner_header}",
                        title=f"Technology Banner Disclosed ({banner_header})",
                        description=(
                            f"Header '{banner_header}: {headers[banner_header][:120]}' "
                            "reveals server/framework details."
                        ),
                        severity=FindingSeverity.INFO,
                        confidence="high",
                        location=url[:1024],
                        cwe_id="CWE-200",
                        remediation_hint=f"Suppress or genericize the '{banner_header}' header.",
                    )
                )

        acao = headers.get("access-control-allow-origin", "").strip()
        if acao == "*":
            findings.append(
                NormalizedFinding(
                    scanner_name=self.name,
                    rule_id="passive-cors-wildcard",
                    title="Permissive CORS Policy (Wildcard Origin)",
                    description="Access-Control-Allow-Origin is set to '*'.",
                    severity=FindingSeverity.LOW,
                    confidence="medium",
                    location=url[:1024],
                    cwe_id="CWE-942",
                    remediation_hint="Restrict CORS origins to explicitly trusted domains.",
                )
            )

        for idx, cookie in enumerate(set_cookies):
            lower = cookie.lower()
            missing_flags = [
                flag
                for flag in ("httponly", "samesite")
                if flag not in lower
            ]
            if url.lower().startswith("https://") and "secure" not in lower:
                missing_flags.append("secure")
            if missing_flags:
                findings.append(
                    NormalizedFinding(
                        scanner_name=self.name,
                        rule_id=f"passive-cookie-flags-{idx}",
                        title="Insecure Cookie Attributes",
                        description=(
                            f"Set-Cookie missing attributes: {', '.join(missing_flags)}."
                        ),
                        severity=FindingSeverity.LOW,
                        confidence="high",
                        location=url[:1024],
                        cwe_id="CWE-614",
                        remediation_hint=(
                            "Set HttpOnly, Secure (on HTTPS), and SameSite=Lax/Strict."
                        ),
                    )
                )

        return findings

    def execute(
        self,
        target_url: str,
        profile: str,
        *,
        timeout_seconds: int = 15,
        max_requests_per_minute: int = 30,
    ) -> ScannerExecutionResult:
        try:
            with httpx.Client(
                timeout=min(timeout_seconds, 30), follow_redirects=False
            ) as client:
                resp = client.get(target_url)
        except httpx.HTTPError as exc:
            raise ScannerExecutionError(f"Passive HTTP check failed: {exc}") from exc

        if len(resp.content) > MAX_RAW_OUTPUT_BYTES:
            raise ScannerExecutionError("Passive HTTP response exceeded size cap.")

        payload = {
            "url": str(resp.url),
            "status_code": resp.status_code,
            "headers": dict(resp.headers),
            "set_cookies": resp.headers.get_list("set-cookie"),
        }
        raw_output = json.dumps(payload, indent=2)
        findings = self.parse_output(raw_output)
        return ScannerExecutionResult(
            scanner_name=self.name,
            scanner_version="1.0.0",
            raw_output=raw_output,
            findings=findings,
        )
