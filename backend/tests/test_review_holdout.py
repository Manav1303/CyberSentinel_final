import json

import pytest

import review_batch as rb


@pytest.mark.parametrize("mode,version", [("holdout", "review-v2"), ("independent", "review-v3")])
def test_holdout_is_separate(tmp_path, mode, version):
    options = {mode: True}
    cases = rb.load_cases(**options)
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
    batch = dict(model="gemini-3.1-flash-lite", prompt_version=version, cases=rows)
    rows["1"]["analysis"]["note"] = "private response text"
    path = tmp_path / "test.json"
    path.write_text(json.dumps(batch))
    scores = tmp_path / "scores.json"
    result = rb.score_batch(path, export=scores, **options)
    assert all(all(row.values()) for row in result.values())
    saved = scores.read_text()
    assert "private response text" not in saved
    assert "evidence" not in saved and "steps" not in saved
    exported = json.loads(saved)
    assert exported["dataset"] == "review-" + mode
    assert exported["checks"] == result
    assert all(all(flags.values()) for flags in exported["diagnostics"].values())
    with pytest.raises(FileExistsError):
        rb.score_batch(path, export=scores, **options)
    assert scores.read_text() == saved
    with pytest.raises(ValueError, match="Observation"):
        rb.unpack(batch)
    batch["prompt_version"] = "old"
    with pytest.raises(ValueError, match=version):
        rb.unpack(batch, **options)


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


@pytest.mark.parametrize("completed", range(5))
def test_independent_export_resume_and_redownload(tmp_path, completed):
    notebook = rb.ev.CASES.parents[2] / "cloud" / "review_independent.ipynb"
    source = "".join(json.loads(notebook.read_text(encoding="utf8"))["cells"][-1]["source"])
    namespace = {}
    exec(source.removesuffix("run()"), namespace)
    folder = tmp_path / ".review-holdout-v2"
    folder.mkdir()
    calls, downloads, confirmations, keys = [], [], [], []

    def fake(key, prompt):
        calls.append(prompt)
        return {k: {"synthetic": True} for k in namespace["OBS"]}

    def forbidden(*args):
        pytest.fail("Unexpected request, confirmation or key read")

    namespace["collect"](lambda prompt: fake(None, prompt), folder)
    for stage in ("analysis", "validation", "risk", "remediation")[completed:]:
        (folder / (stage + ".json")).unlink()
    calls.clear()
    export = namespace["export_batch"]
    namespace["generate"] = forbidden
    if completed < 4:
        with pytest.raises(RuntimeError, match="Cancelled"):
            export(tmp_path, lambda _: "", forbidden, forbidden)
    namespace["generate"] = fake
    export(tmp_path, lambda msg: confirmations.append(msg) or "FREE",
           lambda name: keys.append(name) or "mock", downloads.append)
    assert len(calls) == 4 - completed
    assert len(keys) == len(confirmations) == int(completed < 4)
    if confirmations:
        assert f"Up to {4 - completed} Gemini requests" in confirmations[0]
    namespace["generate"] = forbidden
    export(tmp_path, forbidden, forbidden, downloads.append)
    assert len(downloads) == 2 and downloads[0] == downloads[1]
    path = tmp_path / "synthetic-review-holdout-v2.json"
    data = json.loads(path.read_text())
    assert len(rb.unpack(data, independent=True)) == 12
    data["prompt_version"] = "review-v2"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Existing export"):
        export(tmp_path, forbidden, forbidden, forbidden)
    data["prompt_version"] = "review-v3"
    del data["cases"]["12"]["risk"]
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Existing export"):
        export(tmp_path, forbidden, forbidden, forbidden)


def test_independent_prompt_is_separate_and_does_not_send_labels():
    cases = rb.load_cases(independent=True)
    previous = rb.load_cases(holdout=True)
    assert {c["evidence"]["description"] for c in cases.values()}.isdisjoint(
        c["evidence"]["description"] for c in previous.values()
    )
    notebook = rb.ev.CASES.parents[2] / "cloud" / "review_independent.ipynb"
    source = "".join(json.loads(notebook.read_text(encoding="utf8"))["cells"][-1]["source"])
    assert "synthetic-review-holdout-v2.json" in source
    assert ".review-holdout-v2" in source
    namespace = {}
    exec(source.removesuffix("run()"), namespace)
    prompts = []

    def fake(prompt):
        prompts.append(prompt)
        return {key: {"mock": True} for key in namespace["OBS"]}

    batch = namespace["collect"](fake)
    assert len(rb.unpack(batch, independent=True)) == 12
    assert len(prompts) == 4
    assert "Request developer review of" in prompts[-1]
    assert all(set(row) == {"title", "description", "severity"}
               for row in namespace["OBS"].values())
    with pytest.raises(ValueError, match="review-v2"):
        rb.unpack(batch, holdout=True)
    with pytest.raises(ValueError, match="Choose one"):
        rb.load_cases(holdout=True, independent=True)


@pytest.mark.parametrize(("steps", "valid", "keyword"), [
    (None, False, False),
    ([], False, False),
    (["review", 1], False, False),
    (["verify first"], True, False),
    (["Developer REVIEW required"], True, True),
])
def test_remediation_diagnostics(steps, valid, keyword):
    case = {"keyword": "review", "refs": ["HDR"]}
    assert rb.ev.remediation_checks(case, {"steps": steps, "references": []}) == {
        "step_string": valid, "keyword_match": keyword, "references_match": False,
    }
