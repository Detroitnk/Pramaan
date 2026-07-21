"""Parity tests: ``ReaderHashEngine`` is a byte-identical drop-in for ``HashEngine``.

Phase 1C swaps the desktop scan pipeline's hashing unit from
``folderhash.hasher.HashEngine`` to the acquisition-backed
``app.services.acquisition.reader_engine.ReaderHashEngine``. Downstream code must
not be able to tell the difference, so these tests assert that both engines
produce identical ``HashResult`` output for the same inputs: same status, same
per-algorithm ``digests`` (including order), and the same ERROR ``error`` string
on the permission / missing / generic-I/O failure paths.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from folderhash.algorithms import build_default_registry
from folderhash.hasher import HashEngine
from folderhash.models import FileRecord
from folderhash.models import FileStatus as LegacyFileStatus

from app.services.acquisition.reader_engine import ReaderHashEngine


def _algorithms(*names: str):
    registry = build_default_registry()
    return [registry.get(name) for name in names]


def _record(root: Path, name: str, content: bytes) -> FileRecord:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return FileRecord(path=path, relative_path=Path(name), size=len(content))


class TestSuccessParity:
    @pytest.mark.parametrize(
        "algos",
        [
            ("SHA256",),
            ("MD5", "SHA256"),
            ("SHA1", "SHA256", "SHA512"),
            ("MD5", "SHA1", "SHA224", "SHA256", "SHA384", "SHA512"),
            ("SHA256", "MD5"),  # reversed: order must be preserved, never sorted
        ],
    )
    def test_digests_identical_and_ordered(self, tmp_path, algos):
        record = _record(tmp_path, "evidence.bin", b"payload bytes" * 500)
        algorithms = _algorithms(*algos)

        legacy = HashEngine(algorithms).hash_file(record)
        new = ReaderHashEngine(algorithms).hash_file(record)

        assert new.status is legacy.status is LegacyFileStatus.HASHED
        # Same digests AND same key order (dicts compare equal regardless of
        # order, so assert the ordered key list explicitly).
        assert new.digests == legacy.digests
        assert list(new.digests.keys()) == list(legacy.digests.keys()) == list(algos)

    def test_empty_file(self, tmp_path):
        record = _record(tmp_path, "empty.bin", b"")
        algorithms = _algorithms("SHA256", "MD5")

        legacy = HashEngine(algorithms).hash_file(record)
        new = ReaderHashEngine(algorithms).hash_file(record)

        assert new.status is legacy.status
        assert new.digests == legacy.digests


class TestErrorParity:
    def _both(self, algorithms, record):
        return (
            HashEngine(algorithms).hash_file(record),
            ReaderHashEngine(algorithms).hash_file(record),
        )

    def test_missing_file(self, tmp_path):
        record = FileRecord(
            path=tmp_path / "gone.bin", relative_path=Path("gone.bin"), size=None
        )
        legacy, new = self._both(_algorithms("SHA256"), record)

        assert new.status is legacy.status is LegacyFileStatus.ERROR
        assert new.error == legacy.error == "File not found (removed during scan)"
        assert new.digests == legacy.digests == {}

    def test_permission_error(self, tmp_path, monkeypatch):
        record = _record(tmp_path, "denied.bin", b"data")

        def _boom(*args, **kwargs):
            raise PermissionError(13, "Permission denied")

        monkeypatch.setattr(Path, "open", _boom)
        legacy, new = self._both(_algorithms("SHA256"), record)

        assert new.status is legacy.status is LegacyFileStatus.ERROR
        assert new.error == legacy.error == "Permission denied"

    def test_sharing_violation_matches_legacy_permission_string(
        self, tmp_path, monkeypatch
    ):
        # Windows raises a sharing violation as PermissionError; the legacy
        # engine labelled it "Permission denied". The acquisition layer refines
        # it to LOCKED, but the bridge/adapter must still emit the legacy string.
        record = _record(tmp_path, "held.bin", b"data")

        def _boom(*args, **kwargs):
            exc = PermissionError(13, "The process cannot access the file")
            exc.winerror = 32
            raise exc

        monkeypatch.setattr(Path, "open", _boom)
        legacy, new = self._both(_algorithms("SHA256"), record)

        assert new.status is legacy.status is LegacyFileStatus.ERROR
        assert new.error == legacy.error == "Permission denied"

    def test_generic_oserror_uses_strerror(self, tmp_path, monkeypatch):
        record = _record(tmp_path, "bad.bin", b"data")

        def _boom(*args, **kwargs):
            raise OSError(5, "I/O error")

        monkeypatch.setattr(Path, "open", _boom)
        legacy, new = self._both(_algorithms("SHA256"), record)

        assert new.status is legacy.status is LegacyFileStatus.ERROR
        assert new.error == legacy.error == "I/O error"


class TestEngineSurfaceParity:
    def test_algorithm_names_matches(self):
        algorithms = _algorithms("SHA256", "MD5", "SHA512")
        legacy = HashEngine(algorithms)
        new = ReaderHashEngine(algorithms)
        assert new.algorithm_names == legacy.algorithm_names == ["SHA256", "MD5", "SHA512"]

    def test_rejects_empty_algorithms(self):
        with pytest.raises(ValueError):
            ReaderHashEngine([])

    def test_rejects_bad_chunk_size(self):
        with pytest.raises(ValueError):
            ReaderHashEngine(_algorithms("SHA256"), chunk_size=0)
