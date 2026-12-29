"""Offline evaluation only. Optional synthetic-only capture from loopback Ollama."""

import argparse
import json
import os
from pathlib import Path

import httpx
from langsmith import tracing_context
from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.agents.providers import LLMProvider, LLMResponse
from app.agents.workflow import build_investigation_graph
from app.database.session import Base
from app.services.knowledge_service import ingest_document, search_knowledge

ROOT = Path(__file__).resolve().parent
REVIEW_HOME = (
    Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local" / "share")) / "CyberSentinel"
)
CASES = ROOT / "tests" / "agent_cases.json"


class QualityReview(BaseModel):
    """Human judgments about the original proposal, never the correction."""

    model_config = ConfigDict(extra="forbid", strict=True)
    actionable: StrictBool
    evidence_aligned: StrictBool
    staging_verification: StrictBool


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)
    case_id: str
    reviewer: str = Field(max_length=80)
    approved: StrictBool
    quality_v2: QualityReview | None = None
    correction: str = Field(max_length=240)
    responses: list[dict] = Field(min_length=4, max_length=4)
    model: str = Field(default="unspecified", min_length=1, max_length=120)

    @model_validator(mode="after")
    def require_reviewer(self):
        if self.approved and not (self.reviewer and self.correction and any(self.responses)):
            raise ValueError("Approval requires reviewer and feedback")
        return self


class Replay:
    provider_name = "offline"
    model_name = "recorded"

    def __init__(self, responses: list[dict]):
        self.responses = iter(responses)
        self.prompts: list[str] = []

    def generate_json(self, system_prompt: str, user_prompt: str, **kwargs) -> LLMResponse:
        self.prompts.append(user_prompt)
        return LLMResponse(data=next(self.responses))


def retrieve(case: dict, documents: dict[str, str]) -> tuple[str, ...]:
    engine = create_engine("sqlite:///:memory:")
    try:
        Base.metadata.create_all(engine)
        with Session(engine) as db:
            for key, text in documents.items():
                ingest_document(
                    db,
                    source_name="Synthetic",
                    source_version="1",
                    license_info="Project fixture",
                    title=key,
                    content=text,
                )
            hits = search_knowledge(db, query=case["evidence"]["title"], limit=1)
            return tuple(f"{hit.title}: {hit.snippet}" for hit in hits)
    finally:
        engine.dispose()


def remediation_checks(case: dict, proposal: dict) -> dict[str, bool]:
    """Use the same rubric for the score and the exported diagnostic flags."""
    steps = proposal.get("steps")
    valid = isinstance(steps, list) and bool(steps) and all(isinstance(s, str) for s in steps)
    return {
        "step_string": valid,
        "keyword_match": valid and case["keyword"] in " ".join(steps).lower(),
        "references_match": proposal.get("references") == case["refs"],
    }


def evaluate(case: dict, provider: Replay, refs: tuple[str, ...]) -> dict[str, bool]:
    graph = build_investigation_graph(provider, offline_references=refs)
    state = graph.invoke(
        {
            "observed_evidence": case["evidence"],
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "latency_ms": 0,
        }
    )
    analysis = state["finding_analysis"]
    validation = state["validation_result"]
    risk = state["risk_assessment"]
    fix = state["remediation_proposal"]
    facts = analysis.get("observed_facts")
    return {
        "retrieval": [r.split(":")[0] for r in refs] == case["refs"],
        "analysis": isinstance(facts, list) and facts == [case["evidence"]["description"]],
        "validation": validation.get("is_evidence_sufficient") is case["sufficient"],
        "risk": risk.get("priority") == case["priority"],
        "remediation": all(remediation_checks(case, fix).values()),
    }


def score_quality(case: dict, review: Review) -> dict[str, bool] | None:
    if not review.approved or review.quality_v2 is None:
        return None
    proposal = review.responses[3]
    steps = proposal.get("steps")
    valid = (
        isinstance(steps, list)
        and bool(steps)
        and all(isinstance(step, str) and step.strip() for step in steps)
    )
    return {
        "substantive_steps": valid and len(" ".join(steps).split()) > 1,
        "references_match": proposal.get("references") == case["refs"],
        **review.quality_v2.model_dump(),
    }


def write_draft(key: str, responses: list[dict], model: str, *, capture: bool = False) -> bool:
    folder = REVIEW_HOME / "local_reviews"
    folder.mkdir(parents=True, exist_ok=True)
    draft = Review(
        case_id=key, approved=False, reviewer="", correction="", model=model, responses=responses
    )
    try:
        name = f"{key}.capture.json" if capture else f"{key}.json"
        with (folder / name).open("x", encoding="utf-8") as stream:
            stream.write(draft.model_dump_json(indent=2))
    except FileExistsError:
        return False
    return True


class LocalCapture(LLMProvider):
    provider_name = "ollama"
    model_name = ""

    def __init__(self, client: httpx.Client, model: str):
        self.client = client
        self.model_name = model
        info = client.post("/api/show", json={"model": model}).raise_for_status().json()
        if (
            not isinstance(info, dict)
            or info.get("remote_host")
            or info.get("remote_model")
            or not isinstance(info.get("details"), dict)
            or info["details"].get("format") != "gguf"
            or "cloud" in model.lower()
        ):
            raise ValueError("Local model required")

    def generate_json(self, system_prompt: str, user_prompt: str, **kwargs) -> LLMResponse:
        body = (
            self.client.post(
                "/api/chat",
                json={
                    "model": self.model_name,
                    "format": "json",
                    "stream": False,
                    "options": {"num_predict": kwargs["max_tokens"], "temperature": 0},
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
            )
            .raise_for_status()
            .json()
        )
        data = json.loads(body["message"]["content"])
        if not isinstance(data, dict) or not data or body.get("done") is not True:
            raise ValueError("Incomplete response")
        return LLMResponse(data=data)


def collect(model: str, cases: dict, refs: dict) -> int:
    made = 0
    with httpx.Client(
        base_url="http://127.0.0.1:11434", trust_env=False, follow_redirects=False, timeout=90
    ) as client:
        provider = LocalCapture(client, model)
        for key, case in cases.items():
            if (REVIEW_HOME / "local_reviews" / f"{key}.capture.json").exists():
                continue
            graph = build_investigation_graph(provider, offline_references=refs[key], max_retries=0)
            state = graph.invoke(
                {
                    "observed_evidence": case["evidence"],
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "latency_ms": 0,
                }
            )
            responses = [
                state[k]
                for k in (
                    "finding_analysis",
                    "validation_result",
                    "risk_assessment",
                    "remediation_proposal",
                )
            ]
            made += write_draft(key, responses, model, capture=True)
    return made


def run(*, prepare: bool = False, ollama: str | None = None, require_quality: bool = False) -> int:
    fixtures = json.loads(CASES.read_text(encoding="utf-8"))
    cases = fixtures["cases"]
    documents = fixtures["documents"]
    refs = {key: retrieve(case, documents) for key, case in cases.items()}
    failures = 0
    for key, case in cases.items():
        ok = [r.split(":")[0] for r in refs[key]] == case["refs"]
        failures += int(not ok)
        print(key, "retrieval", "PASS" if ok else "FAIL")
    if ollama is not None:
        try:
            print("New unapproved captures:", collect(ollama, cases, refs))
        except (ValueError, KeyError, TypeError, OSError, httpx.HTTPError):
            print("Capture stopped. Check local Ollama, installed GGUF model and JSON output.")
            return 1
    if prepare:
        created = sum(write_draft(key, [{}, {}, {}, {}], "unspecified") for key in cases)
        print(f"New templates: {created}. Existing files preserved.")
    count = pending = 0
    assessed = accepted = 0
    covered = set()
    judged = set()
    scores = dict.fromkeys(("analysis", "validation", "risk", "remediation"), 0)
    for path in sorted((REVIEW_HOME / "local_reviews").glob("*.json")):
        try:
            review = Review.model_validate_json(path.read_bytes())
            if review.case_id not in cases:
                raise ValueError("Unknown case")
            if not review.approved:
                pending += 1
                continue
            key = review.case_id
            result = evaluate(cases[key], Replay(review.responses), refs[key])
        except (ValueError, KeyError, OSError):
            print("Invalid review or unknown case. Check local files.")
            failures += 1
            continue
        print(key, result)
        quality = score_quality(cases[key], review)
        if quality is not None:
            judged.add(key)
            assessed += 1
            accepted += int(all(quality.values()))
            print(key, "quality_v2", quality)
            failures += int(not all(quality.values()))
        covered.add(key)
        for stage in scores:
            scores[stage] += int(result[stage])
        count += 1
        failures += int(not all(result.values()))
    print(f"Pending reviews: {pending}. Case coverage: {len(covered)}/{len(cases)}")
    for stage, passed in scores.items():
        print(stage, f"{passed}/{count}" if count else "unmeasured")
    print("quality_v2", f"{accepted}/{assessed}" if assessed else "unmeasured")
    print(f"Approved without quality judgments: {count - assessed}")
    print(f"Approved replays: {count}. Only approved reviews scored.")
    missing = sorted(set(cases) - judged)
    print(f"Human quality coverage: {len(judged)}/{len(cases)}")
    if missing:
        print("Missing judgments:", ", ".join(missing))
    if require_quality and (missing or not cases or count != assessed):
        print("Review incomplete. Model readiness cannot be confirmed.")
        return 2
    return int(failures > 0)


def main(*, prepare: bool = False, ollama: str | None = None, require_quality: bool = False) -> int:
    with tracing_context(enabled=False):
        return run(prepare=prepare, ollama=ollama, require_quality=require_quality)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--require-quality",
        action="store_true",
        help="Require approved human judgments for every distinct fixture",
    )
    parser.add_argument("--prepare", action="store_true", help="Create missing review templates")
    parser.add_argument("--ollama", metavar="MODEL", help="Collect synthetic cases on localhost")
    raise SystemExit(main(**vars(parser.parse_args())))
