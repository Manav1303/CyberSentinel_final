import re
import shutil
import xml.etree.ElementTree as ET
from urllib.parse import urlparse

from app.models.entities import FindingSeverity
from app.scanners.base import (
    NormalizedFinding,
    ScannerAdapter,
    ScannerExecutionError,
)


class NmapAdapter(ScannerAdapter):
    """Scoped, safe Nmap service-discovery adapter for explicitly authorized hosts only.

    Restricts scanning to a single target hostname (top 100 ports, polite timing).
    No aggressive/exploit NSE scripts and no broad subnet scanning.
    """

    name = "nmap"
    supported_test_types = ("nmap_safe", "port_scan")

    def is_available(self) -> bool:
        return shutil.which("nmap") is not None or shutil.which("docker") is not None

    def build_command(
        self, target_url: str, profile: str, *, max_requests_per_minute: int
    ) -> list[str]:
        parsed = urlparse(target_url)
        host = parsed.hostname or target_url.strip()
        is_cidr_path = bool(re.fullmatch(r"/\d{1,3}", parsed.path or ""))
        if "/" in host or "*" in host or is_cidr_path:
            raise ScannerExecutionError(
                "CIDR ranges and wildcards are prohibited in Nmap single-host mode."
            )
        args = ["-sV", "-Pn", "--top-ports", "100", "-T3", "-oX", "-", host]
        if shutil.which("nmap") is not None:
            return ["nmap", *args]
        return [
            "docker",
            "run",
            "--rm",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "instrumentisto/nmap:latest",
            *args,
        ]

    def parse_output(self, raw_json: str) -> list[NormalizedFinding]:
        # Guard against XML entity expansion / DTD injection in untrusted scanner output.
        upper = raw_json.upper()
        if "<!DOCTYPE" in upper or "<!ENTITY" in upper:
            raise ScannerExecutionError("Nmap XML rejected: DTD/ENTITY declarations disallowed.")

        try:
            root = ET.fromstring(raw_json)
        except ET.ParseError as exc:
            raise ScannerExecutionError(f"Nmap returned invalid XML: {exc}") from exc

        findings: list[NormalizedFinding] = []
        for host_el in root.findall("host"):
            addr_el = host_el.find("address")
            addr = addr_el.attrib.get("addr", "unknown") if addr_el is not None else "unknown"
            ports_el = host_el.find("ports")
            if ports_el is None:
                continue
            for port_el in ports_el.findall("port"):
                state_el = port_el.find("state")
                if state_el is None or state_el.attrib.get("state") != "open":
                    continue
                port_id = port_el.attrib.get("portid", "unknown")
                protocol = port_el.attrib.get("protocol", "tcp")
                service_el = port_el.find("service")
                svc_name = (
                    service_el.attrib.get("name", "unknown")
                    if service_el is not None
                    else "unknown"
                )
                product = (
                    service_el.attrib.get("product", "") if service_el is not None else ""
                )
                version = (
                    service_el.attrib.get("version", "") if service_el is not None else ""
                )
                banner = " ".join(p for p in (svc_name, product, version) if p).strip()
                findings.append(
                    NormalizedFinding(
                        scanner_name=self.name,
                        rule_id=f"nmap-open-port-{port_id}-{protocol}",
                        title=f"Open Port {port_id}/{protocol} ({svc_name})",
                        description=f"Detected open service '{banner}' on {addr}:{port_id}.",
                        severity=FindingSeverity.INFO,
                        confidence="high",
                        location=f"{addr}:{port_id}/{protocol}",
                        cwe_id="CWE-200",
                        remediation_hint=(
                            "Confirm this port is required for business operation; restrict "
                            "unnecessary services behind a firewall or private network."
                        ),
                    )
                )
        return findings
