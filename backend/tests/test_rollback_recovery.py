"""Exercise destructive migration semantics only on disposable synthetic data."""

import hashlib
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace

from alembic import command
from alembic.config import Config
from app.core import config


def test_phase_six_recovery_requires_database_and_files(tmp_path, monkeypatch):
    database = tmp_path / "sandbox.sqlite"
    url = "sqlite:///" + database.as_posix()
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.setattr(config, "get_settings", lambda: SimpleNamespace(database_url=url))
    migrations = Config()
    migrations.set_main_option(
        "script_location", str(Path(__file__).resolve().parents[1] / "alembic")
    )
    revision = "0006_phase6_intel_automation"
    command.upgrade(migrations, revision)
    report = tmp_path / "sample"
    report.write_bytes(b"synthetic release rehearsal")
    digest = hashlib.sha256(report.read_bytes()).hexdigest()
    backup = tmp_path / "backup.sqlite"
    saved_file = tmp_path / "saved-report"
    with closing(sqlite3.connect(database)) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("""INSERT INTO targets
            (id,canonical_url,hostname,owner_name,organization_name,mode,status,created_at,updated_at)
            VALUES ('owner','https://example.invalid','example.invalid','Demo','Fixture',
                    'LAB','PASSIVE_ONLY',CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)""")
        db.execute(
            """INSERT INTO reports
            (id,target_id,report_type,version,storage_reference,sha256_hash,created_at)
            VALUES ('sample','owner','executive',1,'file://.reports/sample',?,CURRENT_TIMESTAMP)""",
            (digest,),
        )
        db.commit()
        with closing(sqlite3.connect(backup)) as destination:
            db.backup(destination)
        shutil.copyfile(report, saved_file)

    command.downgrade(migrations, "0005_phase5_rag_correlation")
    with closing(sqlite3.connect(database)) as db:
        assert db.execute("SELECT count(*) FROM sqlite_master WHERE name='reports'").fetchone() == (
            0,
        )
    command.upgrade(migrations, revision)
    with closing(sqlite3.connect(database)) as db:
        assert db.execute("SELECT count(*) FROM reports").fetchone() == (0,)
        report.write_bytes(b"wrong file")
        with closing(sqlite3.connect(backup)) as source:
            source.backup(db)
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert db.execute("SELECT version_num FROM alembic_version").fetchone() == (revision,)
        assert db.execute("SELECT target_id,sha256_hash FROM reports").fetchall() == [
            ("owner", digest)
        ]
        assert hashlib.sha256(report.read_bytes()).hexdigest() != digest
        shutil.copyfile(saved_file, report)
        assert hashlib.sha256(report.read_bytes()).hexdigest() == digest
