import shutil

from app.scanners.base import (
    NormalizedFinding,
    ScannerAdapter,
    normalize_severity,
    safe_load_json,
)


class SemgrepAdapter(ScannerAdapter):
    """Semgrep static analysis adapter for authorized source repositories."""

    name = "semgrep"
    supported_test_types = ("sast", "semgrep")

    def is_available(self) -> bool:
        return shutil.which("semgrep") is not None or shutil.which("docker") is not None

    def build_command(
        self, target_url: str, profile: str, *, max_requests_per_minute: int
    ) -> list[str]:
        config = "auto" if profile == "baseline" else profile
        if shutil.which("semgrep") is not None:
            return ["semgrep", "scan", "--config", config, "--json", "--quiet", target_url]
        return [
            "docker",
            "run",
            "--rm",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "semgrep/semgrep:latest",
            "semgrep",
            "scan",
            "--config",
            config,
            "--json",
            "--quiet",
            target_url,
        ]

    def parse_output(self, raw_json: str) -> list[NormalizedFinding]:
        data = safe_load_json(raw_json, self.name)
        findings: list[NormalizedFinding] = []
        for result in data.get("results", []) or []:
            extra = result.get("extra") or {}
            metadata = extra.get("metadata") or {}
            cwe_list = metadata.get("cwe") or []
            cwe_id = str(cwe_list[0]).split(":")[0].strip() if cwe_list else None
            path = str(result.get("path", "unknown"))
            line = (result.get("start") or {}).get("line")
            location = f"{path}:{line}" if line is not None else path
            findings.append(
                NormalizedFinding(
                    scanner_name=self.name,
                    rule_id=str(result.get("check_id", "semgrep-unknown")),
                    title=str(result.get("check_id", "Semgrep Finding")),
                    description=str(extra.get("message", "")),
                    severity=normalize_severity(extra.get("severity")),
                    confidence=str(metadata.get("confidence", "medium")).lower(),
                    location=location[:1024],
                    cwe_id=cwe_id,
                    remediation_hint=str(extra.get("fix", "")) or None,
                )
            )
        return findings
