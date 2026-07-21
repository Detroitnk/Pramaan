"""Phase 1E regression tests: forensic acquisition status preservation.

Verifies that richer forensic states (ACCESS_DENIED, LOCKED, NOT_FOUND,
HASH_FAILED, UNSUPPORTED, PARTIAL) survive the compatibility bridge and reach
the manifest and exports as their specific state -- instead of collapsing to a
generic ERROR -- WITHOUT changing behaviour for ordinary hashed files or
breaking legacy serialization.
"""

from __future__ import annotations

import pickle
from pathlib import Path, PurePosixPath

import pytest

from folderhash.models import FileRecord, FileStatus as LegacyStatus, HashResult
from folderhash.manifest import ManifestGenerator

from app.models.acquisition import AcquisitionResult
from app.models.status import FileStatus as AcqStatus
from app.services.acquisition.compat import to_hash_result
from app.services.acquisition.reader_engine import ReaderHashEngine


def _record(name: str, size: int | None = 10) -> FileRecord:
    return FileRecord(
        path=Path(f"C:/data/{name}"),
        relative_path=PurePosixPath(name),
        size=size,
    )


def _acq(status: AcqStatus, digests: dict[str, str] | None = None) -> AcquisitionResult:
    return AcquisitionResult(
        path="C:/data/x",
        status=status,
        digests=digests or {},
        bytes_read=0,
        acquisition_method="StandardReader",
        error_code=5,
        error_message="System says no",
        retry_recommended=status is AcqStatus.ACCESS_DENIED,
    )


class TestBridgePreservesForensicStatus:
    @pytest.mark.parametrize(
        "acq_status,expected",
        [
            (AcqStatus.ACCESS_DENIED, "access_denied"),
            (AcqStatus.LOCKED, "locked"),
            (AcqStatus.NOT_FOUND, "not_found"),
            (AcqStatus.HASH_FAILED, "hash_failed"),
            (AcqStatus.UNSUPPORTED, "unsupported"),
            (AcqStatus.PARTIAL, "partial"),
        ],
    )
    def test_status_preserved_on_hashresult(self, acq_status, expected):
        result = to_hash_result(_acq(acq_status), _record("x"))
        # Legacy status stays ERROR (contract other subsystems rely on)...
        assert result.status is LegacyStatus.ERROR
        # ...but the finer forensic state is preserved for display.
        assert result.acquisition_status == expected
        assert result.display_status == expected

    def test_acquired_leaves_status_none(self):
        result = to_hash_result(
            _acq(AcqStatus.ACQUIRED, {"SHA256": "d"}), _record("x")
        )
        assert result.status is LegacyStatus.HASHED
        assert result.acquisition_status is None
        # Hashed common path is unchanged: display == legacy status value.
        assert result.display_status == "hashed"


class TestReaderEnginePreservesStatus:
    def test_missing_file_preserves_not_found(self, tmp_path):
        from folderhash.algorithms import build_default_registry

        engine = ReaderHashEngine([build_default_registry().get("SHA256")])
        missing = FileRecord(
            path=tmp_path / "gone.bin",
            relative_path=PurePosixPath("gone.bin"),
            size=None,
        )
        result = engine.hash_file(missing)
        assert result.status is LegacyStatus.ERROR
        assert result.acquisition_status == "not_found"
        # Legacy error string parity is still preserved.
        assert result.error == "File not found (removed during scan)"

    def test_hashed_file_has_no_acquisition_status(self, tmp_path):
        from folderhash.algorithms import build_default_registry

        f = tmp_path / "ok.bin"
        f.write_bytes(b"payload")
        engine = ReaderHashEngine([build_default_registry().get("SHA256")])
        rec = FileRecord(path=f, relative_path=PurePosixPath("ok.bin"), size=7)
        result = engine.hash_file(rec)
        assert result.status is LegacyStatus.HASHED
        assert result.acquisition_status is None
        assert result.display_status == "hashed"


class TestManifestShowsForensicStatus:
    def test_manifest_records_specific_state(self):
        results = [
            HashResult(record=_record("ok.txt"), status=LegacyStatus.HASHED,
                       digests={"SHA256": "d"}),
            HashResult(record=_record("blocked.txt"), status=LegacyStatus.ERROR,
                       error="Permission denied", acquisition_status="access_denied"),
        ]
        doc = ManifestGenerator().generate_dict(
            results, Path("C:/data"), ["SHA256"], include_all_statuses=True
        )
        assert len(doc["files"]) == 2
        by_path = {f["path"]: f for f in doc["files"]}
        assert by_path["ok.txt"]["status"] == "hashed"
        # The protected file keeps its forensic state, not "error".
        assert by_path["blocked.txt"]["status"] == "access_denied"
        assert by_path["blocked.txt"]["hashes"] == {}


class TestBackwardCompatibility:
    def test_legacy_pickle_without_field_still_loads(self):
        """A HashResult pickled before acquisition_status existed must load."""
        result = HashResult(
            record=_record("x"), status=LegacyStatus.HASHED, digests={"SHA256": "d"}
        )
        state = result.__dict__.copy()
        # Simulate an OLD pickle: strip the new attribute entirely.
        state.pop("acquisition_status", None)
        revived = HashResult.__new__(HashResult)
        revived.__dict__.update(state)
        # Missing attribute falls back to the class-level default (None).
        assert revived.acquisition_status is None
        assert revived.display_status == "hashed"

    def test_cli_default_manifest_unchanged(self):
        """CLI baseline (no flag) still omits non-hashed files and status key."""
        results = [
            HashResult(record=_record("ok.txt"), status=LegacyStatus.HASHED,
                       digests={"SHA256": "d"}),
            HashResult(record=_record("bad.txt"), status=LegacyStatus.ERROR,
                       error="x", acquisition_status="locked"),
        ]
        doc = ManifestGenerator().generate_dict(results, Path("C:/data"), ["SHA256"])
        assert len(doc["files"]) == 1
        assert "status" not in doc["files"][0]

    def test_new_field_is_pickle_round_trip_safe(self):
        result = HashResult(
            record=_record("x"), status=LegacyStatus.ERROR,
            error="denied", acquisition_status="access_denied",
        )
        revived = pickle.loads(pickle.dumps(result))
        assert revived.acquisition_status == "access_denied"
        assert revived.display_status == "access_denied"
