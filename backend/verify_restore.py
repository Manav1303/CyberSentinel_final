"""Read-only integrity check for a restored database and its separate file volumes."""
import hashlib
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Evidence, Report


def check_file(root: Path, prefix: str, ref: str, digest: str, size=None) -> bool:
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


def verify(session: Session, reports: Path, evidence: Path):
    results = {}
    for model, root, prefix in (
        (Report, reports, "file://.reports/"), (Evidence, evidence, "file://.evidence/")
    ):
        total = invalid = 0
        for record in session.scalars(select(model).execution_options(yield_per=100)):
            total += 1
            if not check_file(root, prefix, record.storage_reference, record.sha256_hash,
                              getattr(record, "byte_size", None)):
                invalid += 1
        results[model.__tablename__] = (total, invalid)
    return results


if __name__ == "__main__":
    import argparse

    from app.database.session import SessionLocal

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--expected-reports", type=int, required=True)
    parser.add_argument("--expected-evidence", type=int, required=True)
    args = parser.parse_args()
    if not all(path.is_dir() for path in (args.reports, args.evidence)):
        parser.error("Both restored directories must exist")
    with SessionLocal() as db:
        counts = verify(db, args.reports, args.evidence)
    print("Counts (total, invalid)", counts)
    expected = {Report.__tablename__: (args.expected_reports, 0),
                Evidence.__tablename__: (args.expected_evidence, 0)}
    raise SystemExit(int(counts != expected or args.expected_reports + args.expected_evidence < 1))
