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
    result = runner["benchmark"](
        lambda _: {str(i + 1): samples[i % 3] for i in range(12)}
    )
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
