import json

import pytest

import review_batch as rb


def test_holdout_is_separate(tmp_path):
    cases = json.loads(rb.ev.CASES.with_name("review_holdout.json").read_text())
    original = json.loads(rb.ev.CASES.read_text(encoding="utf8"))["cases"]
    descriptions = {c["evidence"]["description"] for c in cases.values()}
    assert len(descriptions) == len(cases) == 12
    assert descriptions.isdisjoint(c["evidence"]["description"] for c in original.values())
    rows = {}
    for i, c in enumerate(cases.values(), 1):
        rows[str(i)] = dict(
            evidence=c["evidence"],
            analysis={"observed_facts": [c["evidence"]["description"]]},
            validation={"is_evidence_sufficient": c["sufficient"]},
            risk={"priority": c["priority"]},
            remediation={"steps": [c["keyword"]], "references": c["refs"]},
        )
    batch = dict(model="gemini-3.1-flash-lite", prompt_version="review-v2", cases=rows)
    path = tmp_path / "test.json"
    path.write_text(json.dumps(batch))
    assert all(all(row.values()) for row in rb.score_batch(path, holdout=True).values())
    with pytest.raises(ValueError, match="Observation"):
        rb.unpack(batch)
    batch["prompt_version"] = "old"
    with pytest.raises(ValueError, match="review-v2"):
        rb.unpack(batch, holdout=True)


def test_holdout_resume_without_duplicate_requests(tmp_path):
    import httpx

    notebook = rb.ev.CASES.parents[2] / "cloud" / "review_holdout.ipynb"
    source = "".join(json.loads(notebook.read_text(encoding="utf8"))["cells"][-1]["source"])
    namespace = {}
    exec(source.removesuffix("run()"), namespace)
    cases = json.loads(rb.ev.CASES.with_name("review_holdout.json").read_text())
    assert list(namespace["OBS"].values()) == [c["evidence"] for c in cases.values()]
    calls = []

    def mock(prompt):
        calls.append(prompt)
        if len(calls) == 3:
            raise httpx.ReadTimeout("synthetic timeout")
        return {key: {"mock": True} for key in namespace["OBS"]}

    collect = namespace["collect"]
    with pytest.raises(RuntimeError, match="Timed out at risk"):
        collect(mock, tmp_path)
    assert len(list(tmp_path.glob("*.json"))) == 2
    result = collect(mock, tmp_path)
    assert len(calls) == 5
    assert calls[2] == calls[3]
    assert collect(mock, tmp_path) == result
    assert len(calls) == 5
    namespace["OBS"]["1"]["description"] = "changed"
    with pytest.raises(ValueError, match="Checkpoint"):
        collect(mock, tmp_path)
    assert len(calls) == 5

    namespace["OBS"]["1"]["description"] = cases["fresh_01"]["evidence"]["description"]
    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(ValueError, match="Invalid response"):
        collect(lambda prompt: {key: {} for key in namespace["OBS"]}, empty)
    assert not list(empty.iterdir())
