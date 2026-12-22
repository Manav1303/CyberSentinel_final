from app.scanners.base import ScannerAdapter
from app.scanners.gitleaks import GitleaksAdapter
from app.scanners.nmap import NmapAdapter
from app.scanners.passive_http import PassiveHttpAdapter
from app.scanners.semgrep import SemgrepAdapter
from app.scanners.trivy import TrivyAdapter
from app.scanners.zap import ZapAdapter

_ADAPTERS: dict[str, ScannerAdapter] = {
    "passive_http": PassiveHttpAdapter(),
    "zap": ZapAdapter(),
    "nmap": NmapAdapter(),
    "semgrep": SemgrepAdapter(),
    "trivy": TrivyAdapter(),
    "gitleaks": GitleaksAdapter(),
}


def get_scanner_adapter(name: str) -> ScannerAdapter | None:
    return _ADAPTERS.get(name.lower().strip())


def list_scanner_adapters() -> list[ScannerAdapter]:
    return list(_ADAPTERS.values())
