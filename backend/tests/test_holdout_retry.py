import json
from pathlib import Path

import httpx
import pytest

path = Path(__file__).resolve().parents[2] / "cloud" / "resume_holdout.ipynb"


@pytest.fixture
def retry(monkeypatch):
    namespace = {"__name__": "simulation"}
    exec("".join(json.loads(path.read_text())["cells"][1]["source"]), namespace)
    delays = []
    monkeypatch.setattr(namespace["time"], "sleep", delays.append)
    return namespace["phase9_retry"], delays


def test_temporary_recovery(retry):
    run, delays = retry
    replies = iter([httpx.ReadTimeout("timeout"), RuntimeError("HTTP 503"), {"ok": True}])

    def send():
        item = next(replies)
        if isinstance(item, Exception):
            raise item
        return item

    assert run(send) == {"ok": True}
    assert delays == [10, 20]


@pytest.mark.parametrize("status", [400, 401, 403, 429, 503])
def test_stop_policy(retry, status):
    run, delays = retry

    def send():
        raise RuntimeError(f"HTTP {status}")

    with pytest.raises(RuntimeError):
        run(send)
    assert delays == ([10, 20] if status == 503 else [])


def test_resume_only_remaining_cases(tmp_path):
    namespace = {"__name__": "simulation"}
    exec("".join(json.loads(path.read_text())["cells"][1]["source"]), namespace)
    calls = []

    def mock(prompt):
        calls.append(prompt)
        return {"1": {}}

    report = namespace["resume"](mock, tmp_path)
    assert len(calls) == 12
    assert len(report["checks"]) == 24
    assert sum(report["totals"].values()) == 82
    assert set(report["diagnostics"]) == {"H19", "H22", "H23", "H24"}
    assert namespace["resume"](mock, tmp_path) == report
    assert len(calls) == 12
