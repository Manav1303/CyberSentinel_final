"""Read-only health and dashboard data checks for the local monitoring profile."""
import json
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
    for expr in sorted(queries):
        query = urlencode({"query": expr})
        result = read("http://127.0.0.1:9090/api/v1/query?" + query)
        if result["status"] != "success" or not result["data"]["result"]:
            raise RuntimeError(f"Missing series for {expr}")
    print("Grafana database healthy. All six Prometheus expressions returned data.")


if __name__ == "__main__":
    for attempt in range(12):
        try:
            check()
            break
        except (URLError, RuntimeError, TimeoutError):
            if attempt == 11:
                raise
            sleep(5)
