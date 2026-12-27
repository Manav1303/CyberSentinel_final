"""Read-only timings against the development dashboard. Print no record contents."""
import hashlib
import json
from math import ceil
from statistics import median
from time import perf_counter
from urllib.request import HTTPRedirectHandler, ProxyHandler, build_opener
from uuid import UUID


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def main():
    client = build_opener(ProxyHandler({}), NoRedirect())
    api = "http://127.0.0.1:8000/api/v1/"
    for route in ("dashboard", "health", "targets", "findings", "reports"):
        url = "http://127.0.0.1:5173/" if route == "dashboard" else api + route
        times = []
        for _ in range(20):
            start = perf_counter()
            with client.open(url, timeout=5) as response:
                body = response.read()
            times.append(1000 * (perf_counter() - start))
            if route == "dashboard":
                valid = b'id="root"' in body
            else:
                data = json.loads(body)
                valid = isinstance(data, list)
                if route == "health":
                    valid = data.get("status") == "ok" and data.get("database") == "connected"
            if not valid:
                raise ValueError(f"Unexpected {route} response")
        print(route, "median/p95 ms", round(median(times), 2),
              round(sorted(times)[ceil(.95 * len(times)) - 1], 2))
    for report in data[:5]:
        key = UUID(report["id"])
        with client.open(api + f"reports/{key}/download", timeout=10) as response:
            if hashlib.file_digest(response, "sha256").hexdigest() != report["sha256_hash"]:
                raise ValueError("PDF checksum mismatch")
    print("PDF checksums verified", len(data[:5]))


if __name__ == "__main__":
    main()
