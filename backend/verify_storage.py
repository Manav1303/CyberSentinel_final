"""Verify synthetic data survives a service replacement in both configured stores."""
import argparse
import os
from pathlib import Path
from uuid import UUID, uuid4


def stores():
    roots = {}
    for key in ("REPORTS_DIR", "EVIDENCE_DIR"):
        root = Path(os.environ.get(key, ""))
        if not root.is_absolute() or root.is_symlink():
            raise ValueError(f"Set {key} to an absolute storage directory")
        roots[key] = root.resolve()
    a, b = roots.values()
    if a == b or a in b.parents or b in a.parents:
        raise ValueError("Separate report and evidence storage is required")
    return roots


def markers(roots, run_id):
    for key, root in roots.items():
        yield root / f".cs-durability-{run_id}", f"{key} {run_id}\n".encode("ascii")


def prepare():
    roots = stores()
    run_id = uuid4()
    created = []
    try:
        for path, payload in markers(roots, run_id):
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                created.append(path)
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
    except OSError:
        for path in created:
            path.unlink(missing_ok=True)
        raise
    return run_id


def confirm(run_id: UUID):
    files = list(markers(stores(), run_id))
    for path, expected in files:
        if path.is_symlink() or not path.is_file():
            raise ValueError("Missing storage marker or unexpected link")
        with path.open("rb") as stream:
            if stream.read(len(expected) + 1) != expected:
                raise ValueError("Storage marker differs from the original")
    # Only remove this rehearsal's markers after both have matched.
    for path, _ in files:
        path.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prepare", action="store_true")
    mode.add_argument("--confirm", type=UUID, metavar="RUN_ID")
    args = parser.parse_args()
    try:
        if args.prepare:
            print(prepare())
        else:
            confirm(args.confirm)
            print("Both storage markers verified and removed.")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
