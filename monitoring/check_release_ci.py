"""Read the public CI results for a specific CyberSentinel main revision."""
import argparse
import json
import re
from urllib.error import HTTPError
from urllib.request import Request, build_opener

from check_dashboard import NoRedirect

REPO = "Manav1303/CyberSentinel_final"
API = f"https://api.github.com/repos/{REPO}"
REQUIRED = {
    "backend": ("Check dependency integrity", "Lint with ruff", "Check staging blueprints",
                "Validate synthetic report examples", "Run pytest"),
    "frontend": (
        "Typecheck", "Check reports, access state and target filtering",
        "Build production bundle", "Start dashboard with local API",
        "Verify both file volumes across backend replacement", "Measure served dashboard and API",
        "Rehearse database restore in a disposable CI database",
        "Compare synthetic files against independently restored PostgreSQL metadata",
        "Test dashboard twice", "Test monitoring readiness", "Start the monitoring profile",
        "Verify Grafana and Prometheus data",
    ),
    "frontend-image": (
        "Verify Compose API URL in the frontend image",
        "Check runtime user, Nginx and compiled API URL",
        "Wait for healthy frontend and verify the served HTML",
    ),
}


def successful(item):
    return item.get("status") == "completed" and item.get("conclusion") == "success"


def verify(revision, run_id, read):
    if not re.fullmatch("[0-9a-f]{40}", revision) or run_id < 1:
        raise ValueError("Supply the full lowercase Git revision and a positive run ID.")
    path = f"/actions/runs/{run_id}"
    run = read(path)
    if (run["repository"]["full_name"].lower() != REPO.lower()
            or run["id"] != run_id or run["head_sha"] != revision
            or run["head_branch"] != "main" or run["event"] != "push"
            or run["path"] != ".github/workflows/ci.yml"):
        raise ValueError("Wrong repository, revision, branch, event or workflow.")
    if not successful(run):
        raise ValueError("Workflow has not completed successfully.")
    attempt = run["run_attempt"]
    if type(attempt) is not int or attempt < 1:
        raise ValueError("Invalid workflow attempt.")
    data = read(f"{path}/attempts/{attempt}/jobs?per_page=100")
    jobs = data["jobs"]
    if len(jobs) != data["total_count"]:
        raise ValueError("Incomplete job listing.")
    for name, required in REQUIRED.items():
        matches = [job for job in jobs if job["name"] == name]
        if len(matches) != 1:
            raise ValueError(f"Missing or duplicate job: {name}")
        job = matches[0]
        if (job["run_id"] != run_id or job["run_attempt"] != attempt
                or job["head_sha"] != revision or not successful(job)):
            raise ValueError(f"Unverified job: {name}")
        for step in required:
            found = [item for item in job["steps"] if item["name"] == step]
            if len(found) != 1 or not successful(found[0]):
                raise ValueError(f"Unverified step: {name} / {step}")
    if read("/commits/main")["sha"] != revision:
        raise ValueError("This revision is no longer the published main branch tip.")
    return attempt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision")
    parser.add_argument("run_id", type=int)
    args = parser.parse_args()
    client = build_opener(NoRedirect())

    def read(path):
        request = Request(API + path, headers={"Accept": "application/vnd.github+json"})
        with client.open(request, timeout=12) as response:
            return json.load(response)

    try:
        attempt = verify(args.revision, args.run_id, read)
    except HTTPError as exc:
        parser.exit(2, f"GitHub returned HTTP {exc.code}. CI remains unverified.\n")
    except (OSError, KeyError, TypeError, AttributeError, json.JSONDecodeError):
        parser.exit(2, "GitHub results unavailable or incomplete. CI remains unverified.\n")
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")
    print(f"Verified main {args.revision}, run {args.run_id}, attempt {attempt}.")
    for name, steps in REQUIRED.items():
        print(f"{name}: {len(steps)} required steps passed")
    print("This verifies CI only. Hosted deployment is a separate check.")


if __name__ == "__main__":
    main()
