import shutil

from app.scanners.base import (
    NormalizedFinding,
    ScannerAdapter,
    normalize_severity,
    safe_load_json,
)


class ZapAdapter(ScannerAdapter):
    """OWASP ZAP baseline adapter for isolated lab and explicitly authorized web targets."""

    name = "zap"
    supported_test_types = ("zap_baseline", "web_passive")

    def is_available(self) -> bool:
        return shutil.which("docker") is not None

    def build_command(
        self, target_url: str, profile: str, *, max_requests_per_minute: int
    ) -> list[str]:
        # Hardened container execution: no host Docker socket, dropped caps, bounded resources.
        return [
            "docker",
            "run",
            "--rm",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--memory=1g",
            "--cpus=1",
            "--network=cybersentinel_lab_net",
            "ghcr.io/zaproxy/zaproxy:stable",
            "zap-baseline.py",
            "-t",
            target_url,
            "-J",
            "/dev/stdout",
            "-I",
        ]

    def parse_output(self, raw_json: str) -> list[NormalizedFinding]:
        data = safe_load_json(raw_json, self.name)
        findings: list[NormalizedFinding] = []
        for site in data.get("site", []) or []:
            site_name = site.get("@name", "")
            for alert in site.get("alerts", []) or []:
                risk_desc = str(alert.get("riskdesc", "Informational")).split(" ")[0]
                confidence = str(alert.get("confidence", "medium")).lower()
                cwe_raw = alert.get("cweid")
                cwe_id = f"CWE-{cwe_raw}" if cwe_raw and str(cwe_raw) not in {"-1", "0"} else None
                instances = alert.get("instances") or []
                location = instances[0].get("uri", site_name) if instances else site_name
                findings.append(
                    NormalizedFinding(
                        scanner_name=self.name,
                        rule_id=str(alert.get("pluginid", "zap-unknown")),
                        title=str(alert.get("name", "ZAP Alert")),
                        description=str(alert.get("desc", "")),
                        severity=normalize_severity(risk_desc),
                        confidence=confidence,
                        location=str(location)[:1024],
                        cwe_id=cwe_id,
                        remediation_hint=str(alert.get("solution", "")) or None,
                    )
                )
        return findings
