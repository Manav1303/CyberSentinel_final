import json
import os
import subprocess
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from app.models.entities import FindingSeverity

MAX_RAW_OUTPUT_BYTES = 10 * 1024 * 1024  # 10 MB data-volume cap
_ALLOWED_SUBPROCESS_ENV_KEYS = (
    "PATH",
    "PATHEXT",
    "SYSTEMROOT",
    "COMSPEC",
    "HOME",
    "USERPROFILE",
    "TMP",
    "TEMP",
    "DOCKER_HOST",
    "DOCKER_CONTEXT",
)


def _minimal_subprocess_env() -> dict[str, str]:
    """Return a minimal OS environment without leaking any application secrets."""
    return {k: os.environ[k] for k in _ALLOWED_SUBPROCESS_ENV_KEYS if k in os.environ}


@dataclass(frozen=True)
class NormalizedFinding:
    scanner_name: str
    rule_id: str
    title: str
    description: str
    severity: FindingSeverity
    confidence: str
    location: str
    cwe_id: str | None = None
    cve_id: str | None = None
    remediation_hint: str | None = None


@dataclass(frozen=True)
class ScannerExecutionResult:
    scanner_name: str
    scanner_version: str
    raw_output: str
    findings: list[NormalizedFinding] = field(default_factory=list)


class ScannerExecutionError(Exception):
    """Raised when a scanner cannot run or exits with an unrecoverable error."""


def normalize_severity(raw: str | None) -> FindingSeverity:
    if not raw:
        return FindingSeverity.INFO
    value = raw.strip().lower()
    if value in {"critical"}:
        return FindingSeverity.CRITICAL
    if value in {"high", "error"}:
        return FindingSeverity.HIGH
    if value in {"medium", "moderate", "warning", "warn"}:
        return FindingSeverity.MEDIUM
    if value in {"low"}:
        return FindingSeverity.LOW
    return FindingSeverity.INFO


class ScannerAdapter(ABC):
    """Common contract for all CyberSentinel isolated security scanner adapters."""

    name: str
    supported_test_types: tuple[str, ...]
    default_timeout_seconds: int = 300

    @abstractmethod
    def is_available(self) -> bool:
        """Return True if the underlying scanner binary or container runtime is available."""

    @abstractmethod
    def build_command(
        self, target_url: str, profile: str, *, max_requests_per_minute: int
    ) -> list[str]:
        """Build a least-privilege, isolated command without app secrets or host Docker socket."""

    @abstractmethod
    def parse_output(self, raw_json: str) -> list[NormalizedFinding]:
        """Deterministically normalize raw scanner JSON output into NormalizedFinding records."""

    def execute(
        self,
        target_url: str,
        profile: str,
        *,
        timeout_seconds: int = 300,
        max_requests_per_minute: int = 30,
    ) -> ScannerExecutionResult:
        if not self.is_available():
            raise ScannerExecutionError(
                f"Scanner '{self.name}' is not installed or available in this environment."
            )
        cmd = self.build_command(
            target_url, profile, max_requests_per_minute=max_requests_per_minute
        )
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                check=False,
                env=_minimal_subprocess_env(),
            )
        except subprocess.TimeoutExpired as exc:
            raise ScannerExecutionError(
                f"Scanner '{self.name}' exceeded timeout of {timeout_seconds}s."
            ) from exc
        except OSError as exc:
            raise ScannerExecutionError(
                f"Failed to launch scanner '{self.name}': {exc}"
            ) from exc

        raw_output = proc.stdout or ""
        if len(raw_output.encode("utf-8")) > MAX_RAW_OUTPUT_BYTES:
            raise ScannerExecutionError(
                f"Scanner '{self.name}' output exceeded {MAX_RAW_OUTPUT_BYTES} byte limit."
            )
        if proc.returncode not in {0, 1, 2}:  # Many scanners use 1/2 to signal findings found
            stderr = (proc.stderr or "").strip()
            raise ScannerExecutionError(
                f"Scanner '{self.name}' failed (exit {proc.returncode}): {stderr[:400]}"
            )

        if not raw_output.strip():
            raise ScannerExecutionError(f"Scanner '{self.name}' produced empty output.")

        findings = self.parse_output(raw_output)
        return ScannerExecutionResult(
            scanner_name=self.name,
            scanner_version="unknown",
            raw_output=raw_output,
            findings=findings,
        )


def safe_load_json(raw_json: str, scanner_name: str) -> Any:
    try:
        return json.loads(raw_json)
    except json.JSONDecodeError as exc:
        raise ScannerExecutionError(
            f"Scanner '{scanner_name}' returned invalid JSON: {exc}"
        ) from exc
