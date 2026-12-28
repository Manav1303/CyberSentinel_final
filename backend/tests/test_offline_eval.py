import json

import pytest

import offline_eval as ev

DATA = json.loads(ev.CASES.read_text(encoding="utf-8"))


@pytest.mark.parametrize("key", DATA["cases"])
def test_offline_replay(key):
    case = DATA["cases"][key]
    refs = ev.retrieve(case, DATA["documents"])
    responses = [
        {"observed_facts": [case["evidence"]["description"]]},
        {"is_evidence_sufficient": case["sufficient"]},
        {"priority": case["priority"]},
        {"steps": [case["keyword"]], "references": case["refs"]},
    ]
    provider = ev.Replay(responses)
    assert all(ev.evaluate(case, provider, refs).values())
    assert len(provider.prompts) == 4
    for prompt in provider.prompts:
        assert prompt.count("</untrusted_scanner_evidence>") == 1
        assert ("background_only" in prompt) == bool(refs)
    result = ev.evaluate(case, ev.Replay([{}, {"is_evidence_sufficient": "false"}, {}, {}]), refs)
    assert [name for name, passed in result.items() if passed] == ["retrieval"]


def test_review_approval(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(ev, "REVIEW_HOME", tmp_path)
    folder = tmp_path / "local_reviews"
    folder.mkdir()
    path = folder / "example.json"
    review = {
        "case_id": "header",
        "reviewer": "fixture",
        "approved": False,
        "correction": "Private feedback text",
        "responses": [{"missing": True}, {}, {}, {}],
    }
    path.write_text(json.dumps(review))
    assert ev.main() == 0
    assert "Approved replays: 0" in capsys.readouterr().out
    review["approved"] = True
    path.write_text(json.dumps(review))
    assert ev.main() == 1
    output = capsys.readouterr().out
    assert "Approved replays: 1" in output
    assert "Private feedback text" not in output
    review["approved"] = "yes"
    path.write_text(json.dumps(review))
    assert ev.main() == 1


def test_templates_and_scores(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(ev, "REVIEW_HOME", tmp_path)
    assert ev.main(prepare=True) == 0
    first = capsys.readouterr().out
    assert "Pending reviews: 12" in first
    assert "risk unmeasured" in first
    path = tmp_path / "local_reviews" / "header.json"
    draft = json.loads(path.read_text())
    assert draft["approved"] is False
    draft["approved"] = True
    with pytest.raises(ValueError):
        ev.Review.model_validate(draft)
    draft.update(reviewer="tester", correction="Check observation")
    draft["responses"][2] = {"priority": "low"}
    original = json.dumps(draft)
    path.write_text(original)
    assert ev.main(prepare=True) == 1
    assert path.read_text() == original
    report = capsys.readouterr().out
    assert "Case coverage: 1/12" in report
    assert "risk 1/1" in report
    assert "validation 0/1" in report


def test_local_capture(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(ev, "REVIEW_HOME", tmp_path)
    client = ev.httpx.Client
    requests = []

    def serve(req):
        assert req.url.host == "127.0.0.1"
        if req.url.path == "/api/show":
            return ev.httpx.Response(200, json={"details": {"format": "gguf"}})
        assert req.url.path == "/api/chat"
        requests.append(req.content)
        return ev.httpx.Response(
            200, json={"done": True, "message": {"content": '{"synthetic":true}'}}
        )

    def local(**kwargs):
        assert kwargs["trust_env"] is False and kwargs["follow_redirects"] is False
        return client(transport=ev.httpx.MockTransport(serve), **kwargs)

    monkeypatch.setattr(ev.httpx, "Client", local)
    assert ev.main(ollama="fixture") == 0
    assert len(requests) == 48
    assert "Approved replays: 0" in capsys.readouterr().out
    files = list((tmp_path / "local_reviews").glob("*.capture.json"))
    assert len(files) == 12
    assert all(json.loads(f.read_text())["approved"] is False for f in files)
    assert ev.main(ollama="fixture") == 0
    assert ev.main(ollama="fixture-cloud") == 1
    assert len(requests) == 48


def test_quality_review_is_separate_and_private(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(ev, "REVIEW_HOME", tmp_path)
    folder = tmp_path / "local_reviews"
    folder.mkdir()
    case = DATA["cases"]["header"]
    proposal = {"steps": ["header"], "references": ["HDR"]}
    data = dict(
        case_id="header",
        reviewer="test",
        approved=True,
        correction="private correction",
        responses=[
            {"observed_facts": [case["evidence"]["description"]]},
            {"is_evidence_sufficient": True},
            {"priority": case["priority"]},
            proposal,
        ],
    )
    path = folder / "review.json"

    def run(expected):
        path.write_text(json.dumps(data))
        assert ev.main() == expected
        output = capsys.readouterr().out
        assert "private correction" not in output
        assert "remediation 1/1" in output
        return output

    assert "quality_v2 unmeasured" in run(0)
    data["quality_v2"] = dict(actionable=True, evidence_aligned=True, staging_verification=True)
    assert "quality_v2 0/1" in run(1)
    proposal["steps"] = ["Add the required header. In staging verify it appears exactly once."]
    assert "quality_v2 1/1" in run(0)
    duplicate = folder / "duplicate.json"
    duplicate.write_text(path.read_text())
    assert ev.main(require_quality=True) == 2
    output = capsys.readouterr().out
    assert "Human quality coverage: 1/12" in output
    assert "private correction" not in output
    duplicate.unlink()
    with monkeypatch.context() as patch:
        subset = tmp_path / "fixtures.json"
        subset.write_text(json.dumps({"cases": {"header": case}, "documents": DATA["documents"]}))
        patch.setattr(ev, "CASES", subset)
        assert ev.main(require_quality=True) == 0
        assert "Human quality coverage: 1/1" in capsys.readouterr().out
    for key in data["quality_v2"]:
        data["quality_v2"][key] = False
        assert "quality_v2 0/1" in run(1)
        data["quality_v2"][key] = True
    proposal["references"] = ["LOG"]
    assert not ev.score_quality(case, ev.Review.model_validate(data))["references_match"]
    data["approved"] = False
    assert ev.score_quality(case, ev.Review.model_validate(data)) is None
    data["quality_v2"]["actionable"] = "true"
    with pytest.raises(ValueError):
        ev.Review.model_validate(data)


def test_review_batch(tmp_path, monkeypatch):
    import review_batch as batch

    monkeypatch.setattr(ev, "REVIEW_HOME", tmp_path)
    rows = {str(i): {"evidence": case["evidence"],
                     **{s: {"fixture": True} for s in batch.STAGES}}
            for i, case in enumerate(DATA["cases"].values(), 1)}
    data = {"model": "gemini-3.1-flash-lite", "cases": rows}
    drafts = batch.unpack(data)
    assert len(drafts) == 12 and all(not d.approved for _, d in drafts)
    path = tmp_path / "batch.json"
    path.write_text(json.dumps(data))
    replies = iter(["nyn", "Needs staging evidence", "SAVE"] + ["skip"] * 11)
    monkeypatch.setattr("builtins.input", lambda prompt: next(replies))
    batch.review_batch(path, "Fixture reviewer")
    files = list((tmp_path / "local_reviews").glob("*.json"))
    assert len(files) == 1
    review = ev.Review.model_validate_json(files[0].read_bytes())
    assert review.quality_v2.evidence_aligned and not review.quality_v2.actionable
    rows["1"]["evidence"] = {}
    with pytest.raises(ValueError):
        batch.unpack(data)
    del rows["1"]
    with pytest.raises(ValueError):
        batch.unpack(data)


def test_batch_comparison_detects_regressions_and_rejects_drift():
    import review_batch as batch

    old = {"a": {"validation": False, "risk": True}}
    new = {"a": {"validation": True, "risk": False}}
    assert batch.compare(old, new) == [
        ("a", "validation", "improved"), ("a", "risk", "regressed")
    ]
    with pytest.raises(ValueError):
        batch.compare(old, {})
    with pytest.raises(ValueError):
        batch.compare(old, {"a": {"validation": True}})


def test_notebook_to_offline_scoring_without_approval(tmp_path, monkeypatch):
    import review_batch as batch

    monkeypatch.setattr(ev, "REVIEW_HOME", tmp_path)
    nb = ev.ROOT.parent / "cloud" / "review_batch.ipynb"
    code = "".join(json.loads(nb.read_text(encoding="utf8"))["cells"][1]["source"])
    # Exercise only the public observations and pure collector with an offline test double.
    import ast

    tree = ast.parse(code)
    tree.body = [node for node in tree.body if isinstance(node, ast.Assign) or
                 (isinstance(node, ast.FunctionDef) and node.name == "collect")]
    scope = {"json": json}
    exec(compile(tree, str(nb), "exec"), scope)
    prompts = []

    def mock(prompt):
        prompts.append(prompt)
        return {key: {"fixture": True} for key in scope["OBS"]}

    result = scope["collect"](mock)
    assert len(prompts) == 4
    assert "intermediate" in prompts[1] and "expected staging" in prompts[3]
    assert result["prompt_version"] == "review-v2"
    path = tmp_path / "sample.json"
    path.write_text(json.dumps(result))
    scores = batch.score_batch(path)
    assert len(scores) == 12
    assert all(row["retrieval"] and not row["validation"] for row in scores.values())
    assert not (tmp_path / "local_reviews").exists()
    with pytest.raises(ValueError):
        scope["collect"](lambda _: {})
