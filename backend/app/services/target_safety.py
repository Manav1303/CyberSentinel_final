import ipaddress
import socket
from dataclasses import dataclass
from urllib.parse import urlparse, urlunparse

from app.core.config import get_settings
from app.models.entities import OperatingMode

PROHIBITED_NETWORKS = (
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("100.64.0.0/10"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),  # Link-local & cloud metadata
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.0.0.0/24"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("224.0.0.0/4"),
    ipaddress.ip_network("240.0.0.0/4"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("::/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
    ipaddress.ip_network("ff00::/8"),
)


class TargetSafetyError(Exception):
    """Raised when a target URL or resolved destination violates safety rules."""


@dataclass(frozen=True)
class CanonicalTarget:
    canonical_url: str
    hostname: str
    path: str


def canonicalize_target_url(raw_url: str) -> CanonicalTarget:
    """Validate and canonicalize an HTTP(S) target URL."""
    cleaned = raw_url.strip()
    parsed = urlparse(cleaned)

    if parsed.scheme.lower() not in {"http", "https"}:
        raise TargetSafetyError("Only http and https URLs are permitted.")
    if parsed.username or parsed.password:
        raise TargetSafetyError("Userinfo credentials in target URLs are prohibited.")
    if not parsed.hostname:
        raise TargetSafetyError("Target URL must include a valid hostname.")

    hostname = parsed.hostname.lower().rstrip(".")
    scheme = parsed.scheme.lower()
    port = parsed.port

    netloc = hostname
    if port is not None and not (
        (scheme == "http" and port == 80) or (scheme == "https" and port == 443)
    ):
        netloc = f"{hostname}:{port}"

    path = parsed.path or "/"
    canonical_url = urlunparse((scheme, netloc, path, "", parsed.query, ""))
    return CanonicalTarget(canonical_url=canonical_url, hostname=hostname, path=path)


def is_prohibited_ip(ip_str: str) -> bool:
    """Return True if IP belongs to loopback, private, link-local, multicast, or reserved."""
    addr = ipaddress.ip_address(ip_str)
    if (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_multicast
        or addr.is_reserved
        or addr.is_unspecified
    ):
        return True
    return any(addr in net for net in PROHIBITED_NETWORKS)


def is_lab_allowlisted(hostname: str) -> bool:
    settings = get_settings()
    allowlist = {host.lower().strip() for host in settings.lab_allowlist_hosts}
    return hostname.lower() in allowlist


def resolve_hostname_ips(hostname: str) -> list[str]:
    """Resolve hostname to unique IP addresses."""
    try:
        ipaddress.ip_address(hostname)
        return [hostname]
    except ValueError:
        pass

    try:
        infos = socket.getaddrinfo(hostname, None, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise TargetSafetyError(f"DNS resolution failed for '{hostname}'.") from exc

    ips: list[str] = []
    for info in infos:
        sockaddr = info[4]
        if sockaddr and sockaddr[0] not in ips:
            ips.append(sockaddr[0])
    if not ips:
        raise TargetSafetyError(f"DNS returned no addresses for '{hostname}'.")
    return ips


def validate_destination_safety(
    raw_url: str,
    mode: OperatingMode,
    *,
    resolve_dns: bool = True,
) -> CanonicalTarget:
    """Validate URL, operating mode allowlist, and resolved IP addresses against SSRF."""
    target = canonicalize_target_url(raw_url)
    lab_allowed = mode == OperatingMode.LAB and is_lab_allowlisted(target.hostname)

    if mode == OperatingMode.LAB and not lab_allowed:
        raise TargetSafetyError(
            f"Host '{target.hostname}' is not in the isolated Lab Mode allowlist."
        )

    # Even if hostname is a literal IP, check it immediately
    literal_ip: ipaddress.IPv4Address | ipaddress.IPv6Address | None = None
    try:
        literal_ip = ipaddress.ip_address(target.hostname)
    except ValueError:
        literal_ip = None

    if literal_ip is not None:
        if is_prohibited_ip(target.hostname) and not lab_allowed:
            raise TargetSafetyError(
                f"Destination IP '{target.hostname}' is in a prohibited network range."
            )
        return target

    if resolve_dns and not lab_allowed:
        resolved_ips = resolve_hostname_ips(target.hostname)
        for ip_str in resolved_ips:
            if is_prohibited_ip(ip_str):
                raise TargetSafetyError(
                    f"Hostname '{target.hostname}' resolved to prohibited IP '{ip_str}'."
                )

    return target


def validate_redirect_destination(
    redirect_url: str,
    mode: OperatingMode,
    allowed_hosts: list[str],
    *,
    resolve_dns: bool = True,
) -> CanonicalTarget:
    """Validate an HTTP redirect target against SSRF/DNS rules and allowed host scope."""
    canonical = validate_destination_safety(redirect_url, mode, resolve_dns=resolve_dns)
    normalized = canonical.hostname.lower().rstrip(".")
    in_scope = False
    for pattern in allowed_hosts:
        p = pattern.lower().strip().rstrip(".")
        if not p:
            continue
        if p.startswith("*."):
            suffix = p[2:]
            if normalized == suffix or normalized.endswith(f".{suffix}"):
                in_scope = True
                break
        elif normalized == p:
            in_scope = True
            break

    if not in_scope:
        raise TargetSafetyError(
            f"Redirect host '{canonical.hostname}' is outside the authorized host scope."
        )
    return canonical
