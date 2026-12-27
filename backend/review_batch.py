"""Review the synthetic Colab export locally. No uploads or automated approvals."""
import argparse
import json
from pathlib import Path

import offline_eval as ev

STAGES = ("analysis", "validation", "risk", "remediation")


def unpack(batch):
    cases = json.loads(ev.CASES.read_text(encoding="utf8"))["cases"]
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
    parser.add_argument("--reviewer", required=True)
    args = parser.parse_args()
    review_batch(args.path, args.reviewer)
