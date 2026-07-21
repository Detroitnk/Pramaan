"""Unit tests for the Evidence Acquisition Layer (Phase 1A foundation).

These tests exercise the new acquisition subsystem in isolation. They must not
depend on -- or affect -- the existing CLI hashing pipeline, which continues to
use ``folderhash.hasher.HashEngine`` and ``folderhash.models.HashResult``.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from app.models.acquisition import AcquisitionResult, AcquisitionSummary
from app.models.status import FileStatus
from app.services.acquisition import ReaderInterface, StandardReader
from folderhash.algorithms import build_default_registry
from folderhash.models import FileRecord


def _record(path: Path, root: Path) -> FileRecord:
    return FileRecord(
        path=path,
        relative_path=path.relative_to(root),
        size=path.stat().st_size if path.exists() else None,
    )


def _reader(*names: str) -> StandardReader:
    registry = build_default_registry()
    algos = [registry.get(n) for n in (names or ("SHA256",))]
    return StandardReader(algos)


class TestStatusEnum:
    def test_is_distinct_from_cli_status(self):
        # The forensic FileStatus must NOT collide with the CLI engine's enum.
        from folderhash.models import FileStatus as CliStatus

        assert FileStatus is not CliStatus
        assert {s.name for s in FileStatus} == {
            "ACQUIRED",
            "ACCESS_DENIED",
            "LOCKED",
            "NOT_FOUND",
            "HASH_FAILED",
            "UNSUPPORTED",
            "PARTIAL",
        }


class TestStandardReader:
    def test_is_a_reader_interface(self):
        assert isinstance(_reader(), ReaderInterface)

    def test_method_name(self):
        assert _reader().method_name == "StandardReader"

    def test_requires_algorithms(self):
        with pytest.raises(ValueError):
            StandardReader([])

    def test_requires_positive_chunk_size(self):
        registry = build_default_registry()
        with pytest.raises(ValueError):
            StandardReader([registry.get("SHA256")], chunk_size=0)

    def test_acquires_and_hashes(self, tmp_path):
        payload = b"forensic evidence payload" * 100
        f = tmp_path / "evidence.bin"
        f.write_bytes(payload)

        result = _reader().acquire(_record(f, tmp_path))

        assert result.status is FileStatus.ACQUIRED
        assert result.hash_value == hashlib.sha256(payload).hexdigest()
        assert result.bytes_read == len(payload)
        assert result.acquisition_method == "StandardReader"
        assert result.error_code is None
        assert result.error_message is None
        assert result.retry_recommended is False

    def test_empty_file(self, tmp_path):
        f = tmp_path / "empty.bin"
        f.write_bytes(b"")

        result = _reader().acquire(_record(f, tmp_path))

        assert result.status is FileStatus.ACQUIRED
        assert result.bytes_read == 0
        assert result.hash_value == hashlib.sha256(b"").hexdigest()

    def test_primary_hash_is_first_algorithm(self, tmp_path):
        payload = b"abc"
        f = tmp_path / "f.bin"
        f.write_bytes(payload)

        result = _reader("MD5", "SHA256").acquire(_record(f, tmp_path))

        assert result.hash_value == hashlib.md5(payload).hexdigest()

    def test_preserves_all_digests_md5_sha256(self, tmp_path):
        payload = b"multi-algorithm evidence" * 50
        f = tmp_path / "multi.bin"
        f.write_bytes(payload)

        result = _reader("MD5", "SHA256").acquire(_record(f, tmp_path))

        assert result.status is FileStatus.ACQUIRED
        assert result.digests == {
            "MD5": hashlib.md5(payload).hexdigest(),
            "SHA256": hashlib.sha256(payload).hexdigest(),
        }
        # digests preserve configuration order; hash_value is the primary (first).
        assert list(result.digests) == ["MD5", "SHA256"]
        assert result.hash_value == hashlib.md5(payload).hexdigest()

    def test_preserves_all_digests_sha1_sha256_sha512(self, tmp_path):
        payload = b"three algorithms" * 40
        f = tmp_path / "three.bin"
        f.write_bytes(payload)

        result = _reader("SHA1", "SHA256", "SHA512").acquire(_record(f, tmp_path))

        assert result.status is FileStatus.ACQUIRED
        assert result.digests == {
            "SHA1": hashlib.sha1(payload).hexdigest(),
            "SHA256": hashlib.sha256(payload).hexdigest(),
            "SHA512": hashlib.sha512(payload).hexdigest(),
        }
        assert result.hash_value == hashlib.sha1(payload).hexdigest()

    def test_failure_has_empty_digests(self, tmp_path):
        missing = tmp_path / "gone.bin"
        record = FileRecord(path=missing, relative_path=Path("gone.bin"), size=None)

        result = _reader("MD5", "SHA256").acquire(record)

        assert result.status is FileStatus.NOT_FOUND
        assert result.digests == {}
        assert result.hash_value is None

    def test_missing_file(self, tmp_path):
        missing = tmp_path / "gone.bin"
        record = FileRecord(path=missing, relative_path=Path("gone.bin"), size=None)

        result = _reader().acquire(record)

        assert result.status is FileStatus.NOT_FOUND
        assert result.hash_value is None
        assert result.bytes_read == 0
        assert result.retry_recommended is False

    def test_directory_is_unsupported(self, tmp_path):
        d = tmp_path / "subdir"
        d.mkdir()
        record = FileRecord(path=d, relative_path=Path("subdir"), size=None)

        result = _reader().acquire(record)

        # Opening a directory raises IsADirectoryError (POSIX) or PermissionError
        # (Windows); both are non-acquired forensic states, never ACQUIRED.
        assert result.status in (FileStatus.UNSUPPORTED, FileStatus.ACCESS_DENIED)
        assert result.hash_value is None

    def test_permission_error_maps_to_access_denied(self, tmp_path, monkeypatch):
        f = tmp_path / "locked.bin"
        f.write_bytes(b"data")

        def _boom(*args, **kwargs):
            raise PermissionError(13, "Permission denied")

        monkeypatch.setattr(Path, "open", _boom)

        result = _reader().acquire(_record(f, tmp_path))

        assert result.status is FileStatus.ACCESS_DENIED
        assert result.hash_value is None
        assert result.retry_recommended is True

    def test_sharing_violation_maps_to_locked(self, tmp_path, monkeypatch):
        f = tmp_path / "held.bin"
        f.write_bytes(b"data")

        def _boom(*args, **kwargs):
            exc = PermissionError(13, "The process cannot access the file")
            exc.winerror = 32  # ERROR_SHARING_VIOLATION
            raise exc

        monkeypatch.setattr(Path, "open", _boom)

        result = _reader().acquire(_record(f, tmp_path))

        assert result.status is FileStatus.LOCKED
        assert result.retry_recommended is True

    def test_generic_oserror_maps_to_hash_failed(self, tmp_path, monkeypatch):
        f = tmp_path / "bad.bin"
        f.write_bytes(b"data")

        def _boom(*args, **kwargs):
            raise OSError(5, "I/O error")

        monkeypatch.setattr(Path, "open", _boom)

        result = _reader().acquire(_record(f, tmp_path))

        assert result.status is FileStatus.HASH_FAILED
        assert result.hash_value is None


class TestAcquisitionResult:
    def test_is_frozen(self):
        result = AcquisitionResult(
            path="x", status=FileStatus.ACQUIRED, digests={"SHA256": "h"}, bytes_read=1,
            acquisition_method="StandardReader", error_code=None,
            error_message=None, retry_recommended=False,
        )
        with pytest.raises(Exception):
            result.status = FileStatus.LOCKED  # type: ignore[misc]


class TestAcquisitionSummary:
    def _res(self, status, method="StandardReader", retry=False, hashed=True):
        return AcquisitionResult(
            path="p", status=status,
            digests={"SHA256": "h"} if (status is FileStatus.ACQUIRED and hashed) else {},
            bytes_read=1, acquisition_method=method, error_code=None,
            error_message=None, retry_recommended=retry,
        )

    def test_from_results_counts(self):
        results = [
            self._res(FileStatus.ACQUIRED),
            self._res(FileStatus.ACQUIRED),
            self._res(FileStatus.ACCESS_DENIED, retry=True),
            self._res(FileStatus.LOCKED, retry=True),
            self._res(FileStatus.NOT_FOUND),
        ]
        summary = AcquisitionSummary.from_results(results, administrator_mode=True)

        assert summary.total_discovered == 5
        assert summary.total_acquired == 2
        assert summary.total_hashed == 2
        assert summary.total_access_denied == 1
        assert summary.total_locked == 1
        assert summary.total_missing == 1
        assert summary.primary_reader_used == "StandardReader"
        assert summary.administrator_mode is True
        assert summary.retry_recommended is True

    def test_from_results_empty(self):
        summary = AcquisitionSummary.from_results([])
        assert summary.total_discovered == 0
        assert summary.total_acquired == 0
        assert summary.primary_reader_used == ""
        assert summary.retry_recommended is False

    def test_explicit_total_discovered_preserved(self):
        # Discovery may find more files than were acquired (e.g. vanished mid-scan).
        summary = AcquisitionSummary.from_results(
            [self._res(FileStatus.ACQUIRED)], total_discovered=10
        )
        assert summary.total_discovered == 10
        assert summary.total_acquired == 1

    def test_is_frozen(self):
        summary = AcquisitionSummary.from_results([])
        with pytest.raises(Exception):
            summary.total_acquired = 99  # type: ignore[misc]
