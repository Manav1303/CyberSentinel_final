"""Offline checks for inventory comparison against an independent recovery source."""
import hashlib

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.database.session as database
import verify_restore as restore
from app.models.entities import Evidence, Report


@pytest.fixture
def inventory(tmp_path, monkeypatch):
    engine = create_engine("sqlite://")
    database.Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    monkeypatch.setattr(database, "SessionLocal", factory)
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    reports = tmp_path / "reports"
    evidence = tmp_path / "evidence"
    reports.mkdir()
    evidence.mkdir()
    with factory.begin() as db:
        for name in ("b", "a"):
            content = f"sample-{name}".encode()
            (reports / name).write_bytes(content)
            db.add(Report(id=name, target_id="owner", storage_reference="file://.reports/" + name,
                          sha256_hash=hashlib.sha256(content).hexdigest()))
        (evidence / "item").write_bytes(b"{}")
        db.add(Evidence(id="log", scan_job_id="job", storage_reference="file://.evidence/item",
                        byte_size=2, sha256_hash=hashlib.sha256(b"{}").hexdigest()))
    args = ["--reports", str(reports), "--evidence", str(evidence),
            "--expected-reports", "2", "--expected-evidence", "1"]
    try:
        yield args, str(tmp_path / "snapshot.restore-manifest.json"), factory
    finally:
        engine.dispose()


def test_record_compare_and_preserve(inventory, tmp_path):
    args, manifest, _ = inventory
    assert restore.main(args + ["--record-manifest", manifest]) == 0
    assert restore.main(args + ["--check-manifest", manifest]) == 0
    with pytest.raises(SystemExit, match="2"):
        restore.main(args + ["--record-manifest", manifest])
    assert restore.main(args + ["--check-manifest", manifest]) == 0
    (tmp_path / "snapshot.restore-manifest.json").write_text("invalid")
    with pytest.raises(SystemExit, match="2"):
        restore.main(args + ["--check-manifest", manifest])


@pytest.mark.parametrize("change", ["owner", "document", "job"])
def test_consistent_but_wrong_restore(inventory, tmp_path, change):
    args, manifest, factory = inventory
    assert restore.main(args + ["--record-manifest", manifest]) == 0
    with factory.begin() as db:
        if change == "owner":
            db.get(Report, "a").target_id = "other"
        elif change == "job":
            db.get(Evidence, "log").scan_job_id = "other"
        else:
            (tmp_path / "reports" / "a").write_bytes(b"different")
            db.get(Report, "a").sha256_hash = hashlib.sha256(b"different").hexdigest()
    assert restore.main(args) == 0
    assert restore.main(args + ["--check-manifest", manifest]) == 1


def test_missing_file_or_count_never_generates_manifest(inventory, tmp_path):
    args, manifest, _ = inventory
    assert restore.main(args[:-1] + ["2", "--record-manifest", manifest]) == 1
    (tmp_path / "evidence" / "item").unlink()
    assert restore.main(args + ["--record-manifest", manifest]) == 1
    assert not list(tmp_path.glob("*.restore-manifest.json"))


def test_requires_explicit_database_and_distinct_roots(inventory, monkeypatch):
    args, _, _ = inventory
    with pytest.raises(SystemExit, match="2"):
        restore.main(args[:3] + [args[1]] + args[4:])
    with pytest.raises(SystemExit, match="2"):
        restore.main(args[:5] + ["0", "--expected-evidence", "0"])
    monkeypatch.delenv("DATABASE_URL")
    with pytest.raises(SystemExit, match="2"):
        restore.main(args)
