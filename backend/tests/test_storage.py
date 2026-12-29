from uuid import uuid4

import pytest

import verify_storage as storage


@pytest.fixture
def roots(monkeypatch, tmp_path):
    for key in ("REPORTS_DIR", "EVIDENCE_DIR"):
        monkeypatch.setenv(key, str(tmp_path / key))
    return storage.stores()


def test_new_process_can_verify_both_roots(roots):
    first = storage.prepare()
    second = storage.prepare()
    storage.confirm(first)
    assert all(not p.exists() for p, _ in storage.markers(roots, first))
    assert all(p.exists() for p, _ in storage.markers(roots, second))
    storage.confirm(second)
    with pytest.raises(ValueError, match="Missing"):
        storage.confirm(first)


def test_same_run_wrong_mount_or_missing_volume(roots):
    run = storage.prepare()
    (a, payload), (b, _) = list(storage.markers(roots, run))
    b.write_bytes(payload)
    with pytest.raises(ValueError, match="differs"):
        storage.confirm(run)
    assert a.exists() and b.exists()
    b.unlink()
    with pytest.raises(ValueError, match="Missing"):
        storage.confirm(run)
    assert a.exists()


def test_existing_files_preserved_on_partial_failure(roots, monkeypatch):
    run = uuid4()
    monkeypatch.setattr(storage, "uuid4", lambda: run)
    (a, _), (b, _) = list(storage.markers(roots, run))
    b.parent.mkdir()
    b.write_bytes(b"keep")
    with pytest.raises(FileExistsError):
        storage.prepare()
    assert b.read_bytes() == b"keep"
    assert not a.exists()


@pytest.mark.parametrize("path", ["", "relative", "same", "nested"])
def test_unsafe_configuration_rejected(roots, monkeypatch, path):
    if path == "same":
        path = str(roots["REPORTS_DIR"])
    if path == "nested":
        path = str(roots["REPORTS_DIR"] / "child")
    monkeypatch.setenv("EVIDENCE_DIR", path)
    with pytest.raises(ValueError):
        storage.prepare()
