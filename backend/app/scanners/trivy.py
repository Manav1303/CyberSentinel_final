import shutil

from app.scanners.base import (
    NormalizedFinding,
    ScannerAdapter,
    normalize_severity,
    safe_load_json,
)


class TrivyAdapter(ScannerAdapter):
    """Trivy dependency/container/IaC scanner adapter."""

    name = "trivy"
    supported_test_types = ("sca", "container", "iac", "trivy")

    def is_available(self) -> bool:
        return shutil.which("trivy") is not None or shutil.which("docker") is not None

    def build_command(
        self, target_url: str, profile: str, *, max_requests_per_minute: int
    ) -> list[str]:
        mode = "fs" if profile == "baseline" else profile
        if shutil.which("trivy") is not None:
            return ["trivy", mode, "--format", "json", "--quiet", target_url]
        return [
            "docker",
            "run",
            "--rm",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "aquasec/trivy:latest",
            mode,
            "--format",
            "json",
            "--quiet",
            target_url,
        ]

    def parse_output(self, raw_json: str) -> list[NormalizedFinding]:
        data = safe_load_json(raw_json, self.name)
        findings: list[NormalizedFinding] = []
        for result in data.get("Results", []) or []:
            target = str(result.get("Target", "unknown"))
            for vuln in result.get("Vulnerabilities", []) or []:
                cve_id = vuln.get("VulnerabilityID")
                cwe_list = vuln.get("CweIDs") or []
                cwe_id = str(cwe_list[0]) if cwe_list else None
                pkg = vuln.get("PkgName", "unknown-pkg")
                installed = vuln.get("InstalledVersion", "")
                fixed = vuln.get("FixedVersion")
                hint = f"Upgrade {pkg} to {fixed}" if fixed else None
                findings.append(
                    NormalizedFinding(
                        scanner_name=self.name,
                        rule_id=str(cve_id or "trivy-vuln"),
                        title=str(vuln.get("Title") or f"{cve_id} in {pkg}"),
                        description=str(vuln.get("Description", "")),
                        severity=normalize_severity(vuln.get("Severity")),
                        confidence="high",
                        location=f"{target} ({pkg}@{installed})"[:1024],
                        cwe_id=cwe_id,
                        cve_id=str(cve_id) if cwe_id else None,
                        remediation_hint=hint,
                    )
                )
        return findings
