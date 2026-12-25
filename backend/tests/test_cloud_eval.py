import json
import runpy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
runner = runpy.run_path(str(ROOT / "cloud/gemini_eval.py"))
fixtures = runner["FIXTURES"]


def test_synthetic_contract():
    assert fixtures == json.loads((ROOT / "backend/tests/agent_cases.json").read_text())
    calls = []

    def mock(prompt):
        _, body = prompt.split("\n", 1)
        data = json.loads(body)
        assert "keyword" not in body and "sufficient" not in body.split("evidence")[0]
        stage = len(calls)
        calls.append(stage)
        answers = {}
        for i, c in enumerate(fixtures["cases"].values(), 1):
            assert len(data["cases"][str(i)]) == stage + 1
            answers[str(i)] = [
                {"observed_facts": [c["evidence"]["description"]]},
                {"sufficient": c["sufficient"]},
                {"priority": c["priority"]},
                {"step": c["keyword"], "references": c["refs"]},
            ][stage]
        return answers

    result = runner["benchmark"](mock)
    assert result["dataset"] == "baseline-v1"
    assert result["prompt_version"] == "v3"
    assert result["rubric_version"] == "v1"
    assert all(d["references_known"] for d in result["diagnostics"].values())
    assert len(calls) == 4
    assert len(result["checks"]) == 12
    assert all(all(v.values()) for v in result["checks"].values())
    assert "description" not in json.dumps(result)
    with pytest.raises(ValueError):
        runner["benchmark"](lambda _: {})
    failed = runner["benchmark"](lambda _: {str(i): {} for i in range(1, 13)})
    assert not any(any(v.values()) for v in failed["checks"].values())


def test_reference_diagnostics():
    samples = [{}, {"references": "HDR"}, {"references": ["OTHER"]}]
    result = runner["benchmark"](lambda _: {str(i + 1): samples[i % 3] for i in range(12)})
    missing, malformed, unknown = list(result["diagnostics"].values())[:3]
    assert not missing["references_present"]
    assert malformed["references_present"] and not malformed["references_valid"]
    assert unknown["references_valid"] and not unknown["references_known"]
    assert "OTHER" not in json.dumps(result)


def test_notebook_matches_runner():
    notebook = json.loads((ROOT / "cloud/gemini_eval.ipynb").read_text())
    assert "".join(notebook["cells"][1]["source"]) == (ROOT / "cloud/gemini_eval.py").read_text()


def test_paired_notebook():
    notebook = json.loads((ROOT / "cloud/paired_eval.ipynb").read_text())
    scope = {"__name__": "offline"}
    exec("".join(notebook["cells"][1]["source"]), scope)
    prompts = []

    def mock(prompt):
        prompts.append(prompt)
        return {str(i): {} for i in range(1, 9)}

    old, new = scope["compare"](mock)
    assert len(prompts) == 5
    assert prompts[3].split("\n", 1)[1] == prompts[4].split("\n", 1)[1]
    assert prompts[3].startswith(scope["V2"])
    assert prompts[4].startswith(runner["STAGES"]["remediation"])
    assert [old["prompt_version"], new["prompt_version"]] == ["v2", "v3"]
    assert old["dataset"] == new["dataset"] == "paired-v1"
    assert list(old["checks"]) == [f"P{i:02}" for i in range(1, 9)]
    assert "description" not in json.dumps([old, new])


def test_fresh_reference_contract():
    def load(name):
        notebook = json.loads((ROOT / "cloud" / name).read_text())
        scope = {"__name__": "offline"}
        exec("".join(notebook["cells"][1]["source"]), scope)
        return scope

    old, fresh = load("paired_eval.ipynb"), load("paired_v4.ipynb")
    assert fresh["V2"] == old["V2"]
    assert fresh["STAGES"]["remediation"] != old["STAGES"]["remediation"]
    cases = fresh["FIXTURES"]["cases"]
    assert list(cases) == [f"Q{i:02}" for i in range(1, 9)]
    prior = {c["evidence"]["description"] for c in old["FIXTURES"]["cases"].values()}
    mapping = {"Cache": ["CACHE"], "Header": ["HDR"], "Logging": ["LOG"], "Unclassified": []}
    answers = {}
    for i, case in enumerate(cases.values(), 1):
        evidence = case["evidence"]
        assert evidence["description"] not in prior
        answers[str(i)] = dict(step=case["keyword"], references=mapping[evidence["title"]])
    calls = []

    def mock(prompt):
        calls.append(prompt)
        return answers

    baseline, candidate = fresh["compare"](mock)
    assert len(calls) == 5
    assert calls[3].split("\n", 1)[1] == calls[4].split("\n", 1)[1]
    assert [r["prompt_version"] for r in (baseline, candidate)] == ["v2", "v4"]
    for report in (baseline, candidate):
        assert report["dataset"] == "paired-v2"
        assert all(row["remediation"] for row in report["checks"].values())
    for i, bad in enumerate(
        [[], ["LOG"], ["HDR"], ["HDR", "HDR"], ["OTHER"], "LOG", ["[]"], ['["HDR"]']], 1
    ):
        answers[str(i)]["references"] = bad
    failed = fresh["benchmark"](mock)
    assert not any(row["remediation"] for row in failed["checks"].values())


def test_independent_cohort():
    def load(name):
        doc = json.loads((ROOT / "cloud" / name).read_text())
        scope = {"__name__": "offline"}
        exec("".join(doc["cells"][1]["source"]), scope)
        return scope

    new = load("independent_v4.ipynb")
    old = load("paired_v4.ipynb")
    assert new["STAGES"] == old["STAGES"] and new["V2"] == old["V2"]
    cases = new["FIXTURES"]["cases"]
    assert list(cases) == [f"R{i:02}" for i in range(1, 17)]
    prior = {
        c["evidence"]["description"]
        for scope in [old, load("paired_eval.ipynb"), runner]
        for c in scope["FIXTURES"]["cases"].values()
    }
    descriptions = {c["evidence"]["description"] for c in cases.values()}
    assert len(descriptions) == 16 and descriptions.isdisjoint(prior)
    calls = []

    def mock(prompt):
        calls.append(prompt)
        return {
            str(i): dict(
                observed_facts=[c["evidence"]["description"]],
                priority=c["priority"],
                sufficient=c["sufficient"],
                step=c["keyword"],
                references=c["refs"],
            )
            for i, c in enumerate(cases.values(), 1)
        }

    reports = new["compare"](mock)
    assert len(calls) == 5 and calls[3].split("\n", 1)[1] == calls[4].split("\n", 1)[1]
    for r in reports:
        assert r["dataset"] == "independent-v1"
        assert all(all(row.values()) for row in r["checks"].values())


def test_v5_independent():
    def load(version):
        notebook = json.loads((ROOT / f"cloud/independent_{version}.ipynb").read_text())
        scope = {"__name__": "offline"}
        exec("".join(notebook["cells"][1]["source"]), scope)
        return scope

    old, new = load("v4"), load("v5")
    assert old["V2"] == new["V2"]
    for stage in ("analysis", "validation", "risk"):
        assert old["STAGES"][stage] == new["STAGES"][stage]
    cases = new["FIXTURES"]["cases"]
    assert list(cases) == [f"S{i:02}" for i in range(1, 17)]
    prior = {c["evidence"]["description"] for c in old["FIXTURES"]["cases"].values()}
    descriptions = {c["evidence"]["description"] for c in cases.values()}
    assert len(descriptions) == 16 and not prior.intersection(descriptions)
    calls = []

    def mock(prompt):
        calls.append(prompt)
        return {
            str(i): {"step": c["keyword"], "references": c["refs"]}
            for i, c in enumerate(cases.values(), 1)
        }

    a, b = new["compare"](mock)
    assert len(calls) == 5 and calls[3].split("\n", 1)[1] == calls[4].split("\n", 1)[1]
    assert a["dataset"] == b["dataset"] == "independent-v2"
    assert (a["prompt_version"], b["prompt_version"]) == ("v2", "v5")
    assert all(row["remediation"] for row in b["checks"].values())


def test_v6_comparison():
    def load(version):
        doc = json.loads((ROOT / f"cloud/independent_{version}.ipynb").read_text())
        scope = {"__name__": "offline"}
        exec("".join(doc["cells"][1]["source"]), scope)
        return scope

    old, new = load("v5"), load("v6")
    assert old["V2"] == new["V2"]
    assert old["STAGES"]["remediation"] != new["STAGES"]["remediation"]
    for stage in ("analysis", "validation", "risk"):
        assert old["STAGES"][stage] == new["STAGES"][stage]
    cases = new["FIXTURES"]["cases"]
    assert list(cases) == [f"T{i:02}" for i in range(1, 17)]
    prior = {
        c["evidence"]["description"]
        for scope in [old, load("v4")]
        for c in scope["FIXTURES"]["cases"].values()
    }
    descriptions = {c["evidence"]["description"] for c in cases.values()}
    assert len(descriptions) == 16 and prior.isdisjoint(descriptions)
    calls = []

    def mock(prompt):
        calls.append(prompt)
        return {str(i): {} for i in range(1, 17)}

    a, b = new["compare"](mock)
    assert len(calls) == 5 and calls[3].split("\n", 1)[1] == calls[4].split("\n", 1)[1]
    assert a["dataset"] == b["dataset"] == "independent-v3"
    assert (a["prompt_version"], b["prompt_version"]) == ("v2", "v6")
    assert not any(row["remediation"] for row in b["checks"].values())
