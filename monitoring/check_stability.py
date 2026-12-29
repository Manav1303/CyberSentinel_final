"""Repeat local readiness checks without reading customer records."""
import argparse
import json
from math import ceil
from statistics import median
from time import monotonic, sleep
from urllib.request import ProxyHandler, build_opener

import check_monitoring
from check_dashboard import NoRedirect


def run(rounds):
    client = build_opener(ProxyHandler({}), NoRedirect())

    def dashboard():
        with client.open("http://127.0.0.1:5173/", timeout=4) as response:
            if b'id="root"' not in response.read():
                raise ValueError("Missing dashboard")

    def health():
        with client.open("http://127.0.0.1:8000/api/v1/health", timeout=4) as response:
            data = json.load(response)
            if not isinstance(data, dict) or data.get("status") != "ok" or data.get("database") != "connected":
                raise ValueError("API unhealthy")

    probes = {"dashboard": dashboard, "health": health, "monitoring": check_monitoring.check}
    timings = {name: [] for name in probes}
    for index in range(rounds):
        if index:
            sleep(30)
        for name, probe in probes.items():
            start = monotonic()
            try:
                probe()
            except (OSError, RuntimeError, ValueError, KeyError, TypeError, check_monitoring.IncompleteRead) as exc:
                print(index + 1, name, type(exc).__name__, flush=True)
            else:
                timings[name].append((monotonic() - start) * 1000)
        print("Round", index + 1, {k: len(v) for k, v in timings.items()}, flush=True)
    for name, values in timings.items():
        if values:
            p95 = sorted(values)[ceil(.95 * len(values)) - 1]
            print(name, "median/p95/max ms", *(round(v, 2) for v in (median(values), p95, max(values))))
    return all(len(values) == rounds for values in timings.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounds", type=int, default=3)
    args = parser.parse_args()
    if not 1 <= args.rounds <= 120:
        parser.error("Choose 1 to 120 rounds, spaced 30 seconds apart.")
    raise SystemExit(0 if run(args.rounds) else 1)
