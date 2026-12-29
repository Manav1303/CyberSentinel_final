"""Read-only health and dashboard data checks for the local monitoring profile."""
import json
from datetime import UTC, datetime
from http.client import IncompleteRead
from math import isfinite
from pathlib import Path
from time import sleep
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import ProxyHandler, build_opener

from check_dashboard import NoRedirect

JOB = "cybersentinel-api"
ALERTS = {"CyberSentinelApiDown", "CyberSentinelFindingsSpike"}


def api_data(payload):
    if (not isinstance(payload, dict) or payload.get("status") != "success"
            or not isinstance(payload.get("data"), dict)):
        raise RuntimeError("Prometheus data unavailable")
    return payload["data"]


def ready_instances(payload, now):
    targets = api_data(payload).get("activeTargets", [])
    instances = set()
    for target in targets:
        labels = target.get("labels", {})
        if labels.get("job") != JOB:
            continue
        if target.get("health") != "up" or not labels.get("instance"):
            raise RuntimeError("CyberSentinel API scrape is down")
        try:
            age = (now - datetime.fromisoformat(target["lastScrape"])).total_seconds()
        except (KeyError, TypeError, ValueError) as exc:
            raise RuntimeError("Missing API scrape timestamp") from exc
        # Allow three missed 15-second scrape intervals plus scheduling jitter.
        if not -15 <= age <= 60:
            raise RuntimeError("API scrape timestamp is stale or clocks disagree")
        instances.add(labels["instance"])
    if not instances:
        raise RuntimeError("CyberSentinel API target is missing")
    return instances


def check_rules(payload, now=None):
    now = now or datetime.now(UTC)
    seen = set()
    for group in api_data(payload).get("groups", []):
        for rule in group.get("rules", []):
            if rule.get("name") in ALERTS:
                if rule.get("type") != "alerting" or rule.get("health") != "ok":
                    raise RuntimeError("CyberSentinel alert rules have not evaluated successfully")
                try:
                    age = (now - datetime.fromisoformat(rule["lastEvaluation"])).total_seconds()
                except (KeyError, TypeError, ValueError) as exc:
                    raise RuntimeError("Missing or invalid alert evaluation timestamp") from exc
                # Two one-minute evaluation intervals plus scheduling jitter.
                if not -15 <= age <= 135:
                    raise RuntimeError("Alert evaluation is stale or clocks disagree")
                seen.add(rule["name"])
    if seen != ALERTS:
        raise RuntimeError("Missing CyberSentinel alert rule")


def check_series(payload, expr, instances):
    data = api_data(payload)
    seen = set()
    if data.get("resultType") != "vector":
        raise RuntimeError(f"Expected an instant vector for {expr}")
    for sample in data.get("result", []):
        labels = sample.get("metric", {})
        if labels.get("job") != JOB or labels.get("instance") not in instances:
            continue
        try:
            _, raw = sample["value"]
            number = float(raw)
        except (KeyError, TypeError, ValueError) as exc:
            raise RuntimeError(f"Malformed value for {expr}") from exc
        if not isfinite(number) or number < 0:
            raise RuntimeError(f"Invalid value for {expr}")
        seen.add(labels["instance"])
    if seen != instances:
        raise RuntimeError(f"Missing series for {expr}")


def check():
    client = build_opener(ProxyHandler({}), NoRedirect())

    def read(url):
        with client.open(url, timeout=4) as response:
            return json.load(response)

    dashboard = json.loads(Path(__file__).with_name("grafana-dashboard.json").read_text())
    queries = {t["expr"] for panel in dashboard["panels"] for t in panel["targets"]}
    if len(queries) != 6:
        raise ValueError("Expected six dashboard expressions")
    if read("http://127.0.0.1:3001/api/health")["database"] != "ok":
        raise RuntimeError("Grafana database unavailable")
    base = "http://127.0.0.1:9090/api/v1/"
    instances = ready_instances(read(base + "targets"), datetime.now(UTC))
    check_rules(read(base + "rules"))
    for expr in sorted(queries):
        query = urlencode({"query": expr})
        check_series(read(base + "query?" + query), expr, instances)
    print("Grafana database healthy. API scrape fresh, both rules evaluated, six series valid.")


def wait_for_monitoring(attempts=18):
    for attempt in range(attempts):
        try:
            check()
            return
        except (URLError, RuntimeError, TimeoutError, ConnectionError, IncompleteRead,
                json.JSONDecodeError) as exc:
            if attempt + 1 == attempts:
                raise
            print(f"Monitoring startup {attempt + 1}/{attempts}: {type(exc).__name__}", flush=True)
            sleep(5)


if __name__ == "__main__":
    wait_for_monitoring()
