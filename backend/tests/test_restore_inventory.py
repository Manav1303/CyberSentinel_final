"""Offline checks for inventory comparison against an independent recovery source."""
import hashlib
import json
import runpy
import shutil
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.database.session as database
import verify_restore as restore
from app.models.entities import Evidence, Report


def test_ci_file_recovery_fixture(tmp_path, monkeypatch):
    script = runpy.run_path(str(Path(__file__).with_name("ci_restore_files.py")))
    monkeypatch.delenv("CI_RESTORE_FIXTURE", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://postgres/synthetic")
    with pytest.raises(RuntimeError, match="disposable"):
        script["main"]("prepare")
    source = create_engine("sqlite:///" + (tmp_path / "original.db").as_posix())
    try:
        script["prepare"](source, tmp_path)
    finally:
        source.dispose()
    shutil.copyfile(tmp_path / "original.db", tmp_path / "copy.db")
    copy = create_engine("sqlite:///" + (tmp_path / "copy.db").as_posix())
    try:
        script["compare"](copy, tmp_path)
        with sessionmaker(bind=copy).begin() as session:
            session.get(Report, "sample").target_id = "other"
        with pytest.raises(ValueError, match="differ"):
            script["compare"](copy, tmp_path)
        (tmp_path / "restored" / "reports" / "sample").unlink()
        with pytest.raises(ValueError, match="counts"):
            script["compare"](copy, tmp_path)
    finally:
        copy.dispose()


def test_independent_restore_across_batch_boundary(tmp_path, monkeypatch):
    """Reopen a separate SQLite copy and verify both copied file trees."""
    source = tmp_path / "source"
    replica = tmp_path / "replica"
    source.mkdir()
    for folder in ("reports", "evidence"):
        (source / folder).mkdir()
    manifest = tmp_path / "source.restore-manifest.json"

    def verify_copy(root, mode):
        url = "sqlite:///" + (root / "db.sqlite").as_posix()
        engine = create_engine(url)
        try:
            factory = sessionmaker(bind=engine)
            monkeypatch.setattr(database, "SessionLocal", factory)
            monkeypatch.setenv("DATABASE_URL", url)
            if mode == "--record-manifest":
                database.Base.metadata.create_all(engine)
                with factory.begin() as session:
                    for index in range(101):
                        name = f"{index:03}"
                        content = f"synthetic-{name}".encode()
                        digest = hashlib.sha256(content).hexdigest()
                        for folder in ("reports", "evidence"):
                            (root / folder / name).write_bytes(content)
                        session.add(Report(id=name, target_id="owner",
                                           storage_reference="file://.reports/" + name,
                                           sha256_hash=digest))
                        session.add(Evidence(id=name, scan_job_id="job", byte_size=len(content),
                                             storage_reference="file://.evidence/" + name,
                                             sha256_hash=digest))
            return restore.main(["--reports", str(root / "reports"),
                                 "--evidence", str(root / "evidence"),
                                 "--expected-reports", "101", "--expected-evidence", "101",
                                 "--exact-files", mode, str(manifest)])
        finally:
            engine.dispose()

    assert verify_copy(source, "--record-manifest") == 0
    shutil.copytree(source, replica)
    source.rename(tmp_path / "unavailable")
    assert verify_copy(replica, "--check-manifest") == 0
    last = replica / "evidence" / "100"
    last.write_bytes(b"synthetic-000")
    assert verify_copy(replica, "--check-manifest") == 1
    last.write_bytes(b"synthetic-100")
    assert verify_copy(replica, "--check-manifest") == 0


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


@pytest.mark.parametrize("field,value", [
    ("version", True), ("version", 2), ("reports", 2.0), ("evidence", True),
    ("sha256", "z" * 64), ("sha256", None), ("extra", 1),
])
def test_invalid_manifest_before_database_access(inventory, monkeypatch, field, value):
    args, manifest, _ = inventory
    assert restore.main(args + ["--record-manifest", manifest]) == 0
    path = Path(manifest)
    data = json.loads(path.read_text())
    data[field] = value
    path.write_text(json.dumps(data))
    monkeypatch.setattr(database, "SessionLocal", lambda: pytest.fail("unexpected DB read"))
    with pytest.raises(SystemExit, match="2"):
        restore.main(args + ["--check-manifest", manifest])


def test_duplicate_or_oversized_manifest(inventory):
    args, manifest, _ = inventory
    assert restore.main(args + ["--record-manifest", manifest]) == 0
    path = Path(manifest)
    valid = path.read_text()
    for text in ('{"version":1,' + valid[1:], valid + " " * 4096):
        path.write_text(text)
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


@pytest.mark.parametrize("folder", ["reports", "evidence"])
def test_extra_entries_are_rejected_only_in_exact_mode(inventory, tmp_path, folder, capsys):
    args, manifest, _ = inventory
    assert restore.main(args + ["--exact-files", "--record-manifest", manifest]) == 0
    root = tmp_path / folder
    extra = root / "private-filename"
    extra.write_bytes(b"private-content")
    assert restore.main(args + ["--check-manifest", manifest]) == 0
    assert restore.main(args + ["--exact-files", "--check-manifest", manifest]) == 1
    assert extra.read_bytes() == b"private-content"
    extra.unlink()
    extra.mkdir()
    assert restore.main(args + ["--exact-files", "--check-manifest", manifest]) == 1
    assert extra.is_dir()
    assert "private" not in capsys.readouterr().out


def test_exact_inventory_unreadable_directory(inventory, monkeypatch, capsys):
    args, manifest, _ = inventory

    def denied(_):
        raise PermissionError("private path")

    monkeypatch.setattr(Path, "iterdir", denied)
    with pytest.raises(SystemExit, match="2"):
        restore.main(args + ["--exact-files", "--record-manifest", manifest])
    assert not Path(manifest).exists()
    assert "private path" not in capsys.readouterr().err


def test_requires_explicit_database_and_distinct_roots(inventory, monkeypatch):
    args, _, _ = inventory
    with pytest.raises(SystemExit, match="2"):
        restore.main(args[:3] + [args[1]] + args[4:])
    parent = str(Path(args[1]).parent)
    for roots in ((parent, args[3]), (args[1], parent)):
        with pytest.raises(SystemExit, match="2"):
            restore.main(["--reports", roots[0], "--evidence", roots[1], *args[4:]])
    with pytest.raises(SystemExit, match="2"):
        restore.main(args[:5] + ["0", "--expected-evidence", "0"])
    monkeypatch.delenv("DATABASE_URL")
    with pytest.raises(SystemExit, match="2"):
        restore.main(args)
