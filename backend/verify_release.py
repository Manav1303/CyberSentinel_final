"""Validate the shared deployment environment without connecting to any service."""
import argparse
from ipaddress import ip_address
from urllib.parse import urlsplit

from pydantic_settings import SettingsError

from app.core.config import Settings
from verify_storage import stores


def shared_host(value, schemes):
    try:
        url = urlsplit(value)
        host = (url.hostname or "").rstrip(".").lower()
        if url.scheme not in schemes or not host or url.port == 0:
            return False
        if host == "localhost" or host.endswith(".localhost") or any(c.isspace() for c in host):
            return False
        try:
            address = ip_address(host)
        except ValueError:
            return True  # Private service names are valid on the provider network.
        return not (address.is_loopback or address.is_unspecified)
    except ValueError:
        return False


def check(*, persistent=False, google=False, dashboard_origin=None):
    failures = []
    try:
        settings = Settings(_env_file=None)
        settings.check_shared_access()
    except (ValueError, SettingsError):
        # Exceptions can include the raw environment. Never send them to build logs.
        return ["Check account, origin and environment configuration."]
    if settings.app_env not in ("staging", "production"):
        failures.append("Select staging or production.")
    if not settings.kill_switch_active:
        failures.append("Keep assessment execution suspended for release verification.")
    if google and not any(a.role == "admin" and a.google_sub for a in settings.access_accounts):
        failures.append("Configure a verified Google administrator for Google sign-in.")
    if not all(shared_host(origin, {"https"}) for origin in settings.cors_origins):
        failures.append("Configure a hosted HTTPS dashboard origin.")
    if dashboard_origin is not None and dashboard_origin not in settings.cors_origins:
        failures.append("The expected dashboard origin is missing from CORS_ORIGINS.")
    if not shared_host(settings.database_url, {"postgresql+psycopg"}):
        failures.append("Configure the managed PostgreSQL connection.")
    if not shared_host(settings.redis_url, {"redis", "rediss"}):
        failures.append("Configure the managed cache connection.")
    if persistent:
        try:
            stores()
        except (OSError, ValueError, RuntimeError):
            failures.append("Configure distinct absolute report and evidence paths.")
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--persistent", action="store_true", help="Check both storage paths")
    parser.add_argument("--google", action="store_true", help="Require a Google administrator")
    parser.add_argument("--dashboard-origin", help="Expected HTTPS origin of the hosted dashboard")
    args = parser.parse_args()
    failures = check(persistent=args.persistent, google=args.google,
                     dashboard_origin=args.dashboard_origin)
    for problem in failures:
        print(problem)
    if not failures:
        print("Configuration checks passed. Live services and sign-in remain unverified.")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
