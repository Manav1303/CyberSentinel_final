"""Read-only integrity check for a restored database and its separate file volumes."""
import argparse
import hashlib
import json
import os
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Evidence, Report


def check_file(root: Path, prefix: str, ref: str, digest: str, size=None) -> bool:
    if not isinstance(ref, str) or not isinstance(digest, str):
        return False
    name = ref.removeprefix(prefix)
    if ref == name or not name or name in (".", "..") or any(c in name for c in "/\\:\x00"):
        return False
    try:
        candidate = root / name
        if candidate.is_symlink() or not candidate.is_file():
            return False
        if candidate.resolve().parent != root.resolve():
            return False
        if size is not None and candidate.stat().st_size != size:
            return False
        with candidate.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest() == digest
    except (OSError, ValueError, RuntimeError):
        return False


def inspect_snapshot(session: Session, reports: Path, evidence: Path):
    results = {}
    fingerprint = hashlib.sha256()
    for model, root, prefix in (
        (Report, reports, "file://.reports/"), (Evidence, evidence, "file://.evidence/")
    ):
        total = invalid = 0
        query = select(model).order_by(model.id).execution_options(yield_per=100)
        for record in session.scalars(query):
            total += 1
            # Include the owning record so reassigned files cannot pass a count-only check.
            owner = record.target_id if model is Report else record.scan_job_id
            row = [model.__tablename__, record.id, owner, record.storage_reference,
                   record.sha256_hash, getattr(record, "byte_size", None)]
            fingerprint.update((json.dumps(row, separators=(",", ":")) + "\n").encode())
            if not check_file(root, prefix, record.storage_reference, record.sha256_hash,
                              getattr(record, "byte_size", None)):
                invalid += 1
        results[model.__tablename__] = (total, invalid)
    return results, fingerprint.hexdigest()


def verify(session: Session, reports: Path, evidence: Path):
    return inspect_snapshot(session, reports, evidence)[0]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--expected-reports", type=int, required=True)
    parser.add_argument("--expected-evidence", type=int, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--record-manifest", type=Path, help="Create a new source fingerprint")
    mode.add_argument("--check-manifest", type=Path, help="Compare with a saved source fingerprint")
    args = parser.parse_args(argv)
    if not os.environ.get("DATABASE_URL", "").strip():
        parser.error("Set DATABASE_URL explicitly for the database being verified")
    if min(args.expected_reports, args.expected_evidence) < 0 or not (
        args.expected_reports or args.expected_evidence
    ):
        parser.error("Expected counts must be nonnegative and include at least one record")
    if not all(path.is_dir() for path in (args.reports, args.evidence)):
        parser.error("Both restored directories must exist")
    if args.reports.samefile(args.evidence):
        parser.error("Use separate report and evidence directories")
    from app.database.session import SessionLocal

    with SessionLocal() as db:
        counts, digest = inspect_snapshot(db, args.reports, args.evidence)
    print("Counts (total, invalid)", counts)
    expected = {Report.__tablename__: (args.expected_reports, 0),
                Evidence.__tablename__: (args.expected_evidence, 0)}
    if counts != expected:
        return 1
    manifest = {"version": 1, "reports": args.expected_reports,
                "evidence": args.expected_evidence, "sha256": digest}
    try:
        if args.record_manifest:
            with args.record_manifest.open("x", encoding="utf8") as stream:
                json.dump(manifest, stream, sort_keys=True)
        if args.check_manifest:
            if json.loads(args.check_manifest.read_text(encoding="utf8")) != manifest:
                print("Restored inventory differs from the source manifest")
                return 1
            print("Restored inventory matches the source manifest")
    except (OSError, ValueError):
        parser.error("Cannot read or create manifest. Use a new path when recording.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
