import shutil

from app.models.entities import FindingSeverity
from app.scanners.base import (
    NormalizedFinding,
    ScannerAdapter,
    safe_load_json,
)


class GitleaksAdapter(ScannerAdapter):
    """Gitleaks secret scanning adapter for authorized source repositories."""

    name = "gitleaks"
    supported_test_types = ("secrets", "gitleaks")

    def is_available(self) -> bool:
        return shutil.which("gitleaks") is not None or shutil.which("docker") is not None

    def build_command(
        self, target_url: str, profile: str, *, max_requests_per_minute: int
    ) -> list[str]:
        args = [
            "detect",
            "--source",
            target_url,
            "--report-format",
            "json",
            "--report-path",
            "/dev/stdout",
            "--redact",
            "--no-banner",
        ]
        if shutil.which("gitleaks") is not None:
            return ["gitleaks", *args]
        return [
            "docker",
            "run",
            "--rm",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "zricethezav/gitleaks:latest",
            *args,
        ]

    def parse_output(self, raw_json: str) -> list[NormalizedFinding]:
        data = safe_load_json(raw_json, self.name)
        items = data if isinstance(data, list) else []
        findings: list[NormalizedFinding] = []
        for leak in items:
            file_path = str(leak.get("File", "unknown"))
            line = leak.get("StartLine")
            location = f"{file_path}:{line}" if line is not None else file_path
            rule_id = str(leak.get("RuleID", "gitleaks-secret"))
            findings.append(
                NormalizedFinding(
                    scanner_name=self.name,
                    rule_id=rule_id,
                    title=str(leak.get("Description") or f"Potential secret ({rule_id})"),
                    description="Potential hardcoded secret detected (value redacted).",
                    severity=FindingSeverity.HIGH,
                    confidence="high",
                    location=location[:1024],
                    cwe_id="CWE-798",
                    remediation_hint=(
                        "Rotate the exposed credential immediately and move it to a "
                        "secret manager or environment variable."
                    ),
                )
            )
        return findings
