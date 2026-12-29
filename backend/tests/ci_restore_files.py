"""Exercise the inventory verifier against two disposable CI databases."""
import hashlib
import os
import shutil
import sys
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateTable

from app.models.entities import Evidence, Report
from verify_restore import inspect_snapshot


def prepare(engine, root):
    source = root / "source"
    source.mkdir(parents=True)
    # Isolate file metadata from the application's other tables. CI separately
    # restores the migrated schema, including its foreign keys.
    with engine.begin() as connection:
        for model in (Report, Evidence):
            connection.execute(CreateTable(model.__table__, include_foreign_key_constraints=[]))
    with Session(engine) as session, session.begin():
        for folder, payload in (("reports", b"synthetic report"), ("evidence", b"{}")):
            directory = source / folder
            directory.mkdir()
            (directory / "sample").write_bytes(payload)
            fields = dict(id="sample", storage_reference=f"file://.{folder}/sample",
                          sha256_hash=hashlib.sha256(payload).hexdigest())
            if folder == "reports":
                session.add(Report(target_id="owner", **fields))
            else:
                session.add(Evidence(scan_job_id="job", byte_size=len(payload), **fields))
    digest = verify(engine, source)
    (root / "source.sha256").write_text(digest, encoding="ascii")
    shutil.copytree(source, root / "restored")
    source.rename(root / "unavailable")


def verify(engine, tree):
    with Session(engine) as session:
        counts, digest = inspect_snapshot(session, tree / "reports", tree / "evidence",
                                          exact_files=True)
    if counts != {"reports": (1, 0), "evidence": (1, 0)}:
        raise ValueError("Unexpected file counts or content")
    return digest


def compare(engine, root):
    if verify(engine, root / "restored") != (root / "source.sha256").read_text(encoding="ascii"):
        raise ValueError("Restored records differ from source inventory")


def main(mode):
    databases = {"prepare": "cs_files_source_ci", "verify": "cs_files_restored_ci"}
    url = make_url(os.environ["DATABASE_URL"])
    if (os.environ.get("CI_RESTORE_FIXTURE") != "1" or url.host != "postgres"
            or url.drivername != "postgresql+psycopg" or url.query):
        raise RuntimeError("Requires the disposable Compose CI environment")
    engine = create_engine(url.set(database=databases[mode]))
    try:
        action = prepare if mode == "prepare" else compare
        action(engine, Path("/tmp/cs-files-ci"))
    finally:
        engine.dispose()
    print("File recovery rehearsal passed", mode)


if __name__ == "__main__":
    main(sys.argv[1])
