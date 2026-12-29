"""Review the synthetic Colab export locally. No uploads or automated approvals."""
import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import offline_eval as ev

STAGES = ("analysis", "validation", "risk", "remediation")


def load_cases(holdout=False, independent=False):
    if holdout and independent:
        raise ValueError("Choose one evaluation set")
    if not holdout and not independent:
        return json.loads(ev.CASES.read_text(encoding="utf8"))["cases"]
    name = "review_independent.json" if independent else "review_holdout.json"
    return json.loads(ev.CASES.with_name(name).read_text(encoding="utf8"))


def unpack(batch, *, holdout=False, independent=False):
    cases = load_cases(holdout, independent)
    if holdout or independent:
        expected = "review-v3" if independent else "review-v2"
        if batch.get("prompt_version") != expected:
            raise ValueError(f"Expected {expected}")
    rows = batch["cases"]
    if batch["model"] != "gemini-3.1-flash-lite" or set(rows) != {
        str(i) for i in range(1, len(cases) + 1)
    }:
        raise ValueError("Unexpected model or incomplete batch")
    drafts = []
    for i, (key, case) in enumerate(cases.items(), 1):
        row = rows[str(i)]
        if row["evidence"] != case["evidence"]:
            raise ValueError("Observation mismatch")
        responses = [row[s] for s in STAGES]
        if not all(isinstance(item, dict) and item for item in responses):
            raise ValueError("Empty stage")
        draft = ev.Review(case_id=key, model=batch["model"], responses=responses,
                          reviewer="", correction="", approved=False)
        drafts.append((row["evidence"], draft))
    return drafts


def score_batch(path, *, holdout=False, independent=False, export=None):
    """Run original rubric on unedited responses without recording human approval."""
    fixtures = json.loads(ev.CASES.read_text(encoding="utf8"))
    cases = load_cases(holdout, independent)
    batch = json.loads(path.read_text(encoding="utf8"))
    results = {}
    diagnostics = {}
    with ev.tracing_context(enabled=False):
        for _, draft in unpack(batch, holdout=holdout, independent=independent):
            case = cases[draft.case_id]
            refs = ev.retrieve(case, fixtures["documents"])
            results[draft.case_id] = ev.evaluate(case, ev.Replay(draft.responses), refs)
            if export is not None:
                diagnostics[draft.case_id] = ev.remediation_checks(case, draft.responses[-1])
    if export is not None:
        dataset = "review-independent" if independent else (
            "review-holdout" if holdout else "review-original"
        )
        prompt = batch.get("prompt_version", "unversioned")
        if dataset == "review-original" and prompt not in ("unversioned", "review-v2"):
            raise ValueError("Unexpected original prompt version")
        # Emit only fixed metadata, fixture IDs and booleans. Never copy response text.
        report = {
            "version": 1, "dataset": dataset, "model": batch["model"],
            "timestamp": datetime.now(UTC).isoformat(), "prompt_version": prompt,
            "rubric_version": "v1", "checks": results, "diagnostics": diagnostics,
        }
        with export.open("x", encoding="utf8") as stream:
            json.dump(report, stream, indent=2, allow_nan=False)
    return results


def summarize(results):
    print("Automated checks only. No human judgments recorded.")
    for stage in next(iter(results.values())):
        misses = [key for key, row in results.items() if not row[stage]]
        print(stage, len(results) - len(misses), "/", len(results), "misses", ", ".join(misses))
    print("All checks", sum(all(r.values()) for r in results.values()), "/", len(results))


def compare(baseline, candidate):
    if baseline.keys() != candidate.keys():
        raise ValueError("Case sets differ")
    changes = []
    for key, before in baseline.items():
        after = candidate[key]
        if before.keys() != after.keys():
            raise ValueError("Rubrics differ")
        for stage, passed in before.items():
            if passed != after[stage]:
                changes.append((key, stage, "regressed" if passed else "improved"))
    return changes


def review_batch(path, reviewer):
    drafts = unpack(json.loads(path.read_text(encoding="utf8")))
    folder = ev.REVIEW_HOME / "local_reviews"
    folder.mkdir(parents=True, exist_ok=True)
    for evidence, draft in drafts:
        dest = folder / f"{draft.case_id}.human.json"
        if dest.exists():
            previous = ev.Review.model_validate_json(dest.read_bytes())
            if previous.responses != draft.responses or previous.model != draft.model:
                raise ValueError("Different batch already reviewed. Existing decisions preserved.")
            continue
        print(draft.case_id, json.dumps(evidence), json.dumps(draft.responses, indent=2))
        prompt = "Actionable, evidence aligned, staging verification? Three y/n letters or skip: "
        answer = input(prompt).strip().lower()
        if answer == "skip":
            continue
        if len(answer) != 3 or set(answer) - set("yn"):
            raise ValueError("Expected three y/n letters")
        note = input("Reviewer feedback (required, 240 characters max): ")
        record = ev.Review.model_validate({
            **draft.model_dump(), "approved": True, "reviewer": reviewer, "correction": note,
            "quality_v2": dict(zip(("actionable", "evidence_aligned", "staging_verification"),
                                   [x == "y" for x in answer], strict=True)),
        })
        if input("Type SAVE to record this review, including negative judgments: ") == "SAVE":
            with dest.open("x", encoding="utf8") as stream:
                stream.write(record.model_dump_json(indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--reviewer")
    mode.add_argument("--holdout", action="store_true")
    mode.add_argument("--independent", action="store_true")
    mode.add_argument("--score", action="store_true")
    mode.add_argument("--compare", type=Path, metavar="BASELINE")
    parser.add_argument("--export", type=Path, help="Create a new score-only dashboard JSON file")
    args = parser.parse_args()
    if args.export and (args.reviewer is not None or args.compare is not None):
        parser.error("--export requires --score, --holdout or --independent")
    if args.reviewer is not None:
        review_batch(args.path, args.reviewer)
    else:
        try:
            results = score_batch(args.path, holdout=args.holdout, independent=args.independent,
                                  export=args.export)
        except FileExistsError:
            parser.error("The score file already exists. Choose a new output name.")
        except OSError:
            parser.error("Check the input file and output folder permissions.")
        except (KeyError, TypeError, ValueError):
            parser.error("The batch is incomplete or does not match the selected evaluation set.")
        summarize(results)
        if args.compare:
            for change in compare(score_batch(args.compare), results):
                print(*change)
