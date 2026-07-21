"""Unit tests for the Phase 1B acquisition orchestration layer.

Covers :class:`AcquisitionOrchestrator` (driving a reader over records,
cancellation, aggregation) and the ``to_hash_result`` compatibility bridge.
These exercise only the new, standalone acquisition subsystem; they must not
depend on or alter the existing scan pipeline.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from folderhash.algorithms import build_default_registry
from folderhash.models import FileRecord
from folderhash.models import FileStatus as LegacyFileStatus

from app.models.acquisition import AcquisitionResult, AcquisitionSummary
from app.models.status import FileStatus
from app.services.acquisition import (
    AcquisitionOrchestrator,
    AcquisitionOutcome,
    ReaderInterface,
    StandardReader,
    to_hash_result,
)
from app.services.acquisition.orchestrator import detect_administrator_mode


def _algorithms(*names: str):
    registry = build_default_registry()
    return [registry.get(name) for name in (names or ("SHA256",))]


def _record(root: Path, name: str, content: bytes) -> FileRecord:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return FileRecord(path=path, relative_path=Path(name), size=len(content))


class _StubReader(ReaderInterface):
    """Reader returning pre-canned results, for deterministic orchestration."""

    def __init__(self, results: dict[str, AcquisitionResult]) -> None:
        self._results = results
        self.calls: list[str] = []

    @property
    def method_name(self) -> str:
        return "StubReader"

    def acquire(self, record: FileRecord) -> AcquisitionResult:
        self.calls.append(str(record.path))
        return self._results[record.relative_path.as_posix()]


def _acq(path: str, status: FileStatus, digest: str | None = None) -> AcquisitionResult:
    digests = {"SHA256": digest} if (status is FileStatus.ACQUIRED and digest) else {}
    return AcquisitionResult(
        path=path,
        status=status,
        digests=digests,
        bytes_read=len(digest or "") if status is FileStatus.ACQUIRED else 0,
        acquisition_method="StubReader",
        error_code=None if status is FileStatus.ACQUIRED else 5,
        error_message=None if status is FileStatus.ACQUIRED else "denied",
        retry_recommended=status is FileStatus.ACCESS_DENIED,
    )


class TestOrchestratorHappyPath:
    def test_acquire_all_over_standard_reader(self, tmp_path):
        records = [
            _record(tmp_path, "a.txt", b"alpha"),
            _record(tmp_path, "sub/b.bin", bytes(range(64))),
        ]
        orch = AcquisitionOrchestrator.with_standard_reader(
            _algorithms("SHA256"), administrator_mode=False
        )
        outcome = orch.acquire_all(records)

        assert isinstance(outcome, AcquisitionOutcome)
        assert outcome.cancelled is False
        assert len(outcome.results) == 2
        assert all(r.status is FileStatus.ACQUIRED for r in outcome.results)
        assert all(r.hash_value for r in outcome.results)
        assert outcome.summary.total_discovered == 2
        assert outcome.summary.total_acquired == 2
        assert outcome.summary.total_hashed == 2
        assert outcome.summary.primary_reader_used == "StandardReader"

    def test_hash_matches_engine(self, tmp_path):
        """Orchestrated digest must equal a direct hashlib digest."""
        import hashlib

        content = b"forensic evidence bytes" * 10
        record = _record(tmp_path, "e.dat", content)
        orch = AcquisitionOrchestrator.with_standard_reader(_algorithms("SHA256"))
        outcome = orch.acquire_all([record])

        assert outcome.results[0].hash_value == hashlib.sha256(content).hexdigest()


class TestOrchestratorAggregation:
    def test_mixed_statuses_aggregate(self):
        reader = _StubReader(
            {
                "ok.txt": _acq("ok.txt", FileStatus.ACQUIRED, "deadbeef"),
                "denied.txt": _acq("denied.txt", FileStatus.ACCESS_DENIED),
                "locked.txt": _acq("locked.txt", FileStatus.LOCKED),
                "gone.txt": _acq("gone.txt", FileStatus.NOT_FOUND),
            }
        )
        records = [
            FileRecord(path=Path(f"C:/{n}"), relative_path=Path(n), size=1)
            for n in ("ok.txt", "denied.txt", "locked.txt", "gone.txt")
        ]
        orch = AcquisitionOrchestrator(reader, administrator_mode=True)
        outcome = orch.acquire_all(records)

        s = outcome.summary
        assert s.total_discovered == 4
        assert s.total_acquired == 1
        assert s.total_hashed == 1
        assert s.total_access_denied == 1
        assert s.total_locked == 1
        assert s.total_missing == 1
        assert s.administrator_mode is True
        assert s.retry_recommended is True  # ACCESS_DENIED recommends retry

    def test_on_result_callback_invoked_in_order(self):
        reader = _StubReader(
            {n: _acq(n, FileStatus.ACQUIRED, "aa") for n in ("1", "2", "3")}
        )
        records = [
            FileRecord(path=Path(f"C:/{n}"), relative_path=Path(n), size=1)
            for n in ("1", "2", "3")
        ]
        seen: list[str] = []
        orch = AcquisitionOrchestrator(reader, administrator_mode=False)
        orch.acquire_all(
            records, on_result=lambda rec, res: seen.append(rec.relative_path.as_posix())
        )
        assert seen == ["1", "2", "3"]


class TestOrchestratorCancellation:
    def test_cancellation_stops_early(self):
        reader = _StubReader(
            {n: _acq(n, FileStatus.ACQUIRED, "aa") for n in ("1", "2", "3", "4")}
        )
        records = [
            FileRecord(path=Path(f"C:/{n}"), relative_path=Path(n), size=1)
            for n in ("1", "2", "3", "4")
        ]
        # Cancel once two files have been processed.
        orch = AcquisitionOrchestrator(reader, administrator_mode=False)
        outcome = orch.acquire_all(
            records,
            total_discovered=4,
            cancellation_requested=lambda: len(reader.calls) >= 2,
        )
        assert outcome.cancelled is True
        assert len(outcome.results) == 2
        # Discovered count is preserved so the shortfall is visible downstream.
        assert outcome.summary.total_discovered == 4
        assert outcome.summary.total_acquired == 2


class TestAdministratorDetection:
    def test_detect_never_raises(self):
        assert isinstance(detect_administrator_mode(), bool)

    def test_explicit_override_wins(self):
        reader = _StubReader({})
        assert AcquisitionOrchestrator(reader, administrator_mode=True).administrator_mode
        assert not AcquisitionOrchestrator(
            reader, administrator_mode=False
        ).administrator_mode


class TestHashResultCompat:
    def test_acquired_maps_to_hashed(self):
        record = FileRecord(path=Path("C:/x.txt"), relative_path=Path("x.txt"), size=3)
        result = _acq("C:/x.txt", FileStatus.ACQUIRED, "cafef00d")
        legacy = to_hash_result(result, record, "SHA256")

        assert legacy.status is LegacyFileStatus.HASHED
        assert legacy.digests == {"SHA256": "cafef00d"}
        assert legacy.record is record
        assert legacy.error is None

    @pytest.mark.parametrize(
        "status",
        [
            FileStatus.ACCESS_DENIED,
            FileStatus.LOCKED,
            FileStatus.NOT_FOUND,
            FileStatus.HASH_FAILED,
            FileStatus.UNSUPPORTED,
            FileStatus.PARTIAL,
        ],
    )
    def test_non_acquired_maps_to_error(self, status):
        record = FileRecord(path=Path("C:/x.txt"), relative_path=Path("x.txt"), size=3)
        result = _acq("C:/x.txt", status)
        legacy = to_hash_result(result, record, "SHA256")

        assert legacy.status is LegacyFileStatus.ERROR
        assert legacy.digests == {}
        assert legacy.error  # a reason is preserved

    def test_acquired_without_digest_is_error(self):
        record = FileRecord(path=Path("C:/x.txt"), relative_path=Path("x.txt"), size=3)
        result = _acq("C:/x.txt", FileStatus.ACQUIRED, digest=None)
        legacy = to_hash_result(result, record, "SHA256")
        assert legacy.status is LegacyFileStatus.ERROR

    def test_bridge_preserves_all_digests(self):
        """The compat bridge must copy EVERY algorithm's digest, not just one."""
        record = FileRecord(path=Path("C:/x.txt"), relative_path=Path("x.txt"), size=3)
        full = {"MD5": "m", "SHA1": "s1", "SHA256": "s256", "SHA512": "s512"}
        result = AcquisitionResult(
            path="C:/x.txt",
            status=FileStatus.ACQUIRED,
            digests=full,
            bytes_read=3,
            acquisition_method="StandardReader",
            error_code=None,
            error_message=None,
            retry_recommended=False,
        )
        legacy = to_hash_result(result, record)

        assert legacy.status is LegacyFileStatus.HASHED
        assert legacy.digests == full  # no digest dropped

    def test_round_trip_through_orchestrator(self, tmp_path):
        """Acquire a real file, bridge it, and confirm a usable HashResult."""
        import hashlib

        content = b"round trip"
        record = _record(tmp_path, "rt.txt", content)
        orch = AcquisitionOrchestrator.with_standard_reader(
            _algorithms("SHA1", "SHA256", "SHA512")
        )
        outcome = orch.acquire_all([record])
        legacy = to_hash_result(outcome.results[0], record)

        assert legacy.status is LegacyFileStatus.HASHED
        # Every configured algorithm survives the round trip, not just SHA1.
        assert legacy.digests == {
            "SHA1": hashlib.sha1(content).hexdigest(),
            "SHA256": hashlib.sha256(content).hexdigest(),
            "SHA512": hashlib.sha512(content).hexdigest(),
        }
