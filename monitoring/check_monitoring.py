"""Read-only health and dashboard data checks for the local monitoring profile."""
import json
from http.client import IncompleteRead
from pathlib import Path
from time import sleep
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import ProxyHandler, build_opener

from check_dashboard import NoRedirect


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
    if read("http://127.0.0.1:9090/api/v1/targets")["status"] != "success":
        raise RuntimeError("Prometheus targets unavailable")
    for expr in sorted(queries):
        query = urlencode({"query": expr})
        result = read("http://127.0.0.1:9090/api/v1/query?" + query)
        if result["status"] != "success" or not result["data"]["result"]:
            raise RuntimeError(f"Missing series for {expr}")
    print("Grafana database healthy. All six Prometheus expressions returned data.")


def wait_for_monitoring(attempts=12):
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
