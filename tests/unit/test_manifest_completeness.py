"""Phase 1D regression tests: pipeline file-count consistency.

The Evidence Acquisition Framework guarantees that every discovered file
survives the whole pipeline. These tests lock in the fix for the 11-vs-10
defect: a folder containing a protected (ACCESS_DENIED / ERROR) file used to
produce a manifest with fewer entries than the renderer emitted, tripping the
Integrity Validator.

Covered:
    * Manifest completeness (all statuses, empty hashes preserved).
    * CLI "clean baseline" contract is unchanged by default.
    * Multi-algorithm digests preserved for hashed files.
    * IntegrityValidator passes when an unhashed forensic entry is present.
    * Full V2 export (PDF) of a mixed-state scan passes integrity end-to-end.
"""

from __future__ import annotations

from pathlib import Path, PurePosixPath

import pytest

from folderhash.manifest import ManifestGenerator
from folderhash.models import FileRecord, FileStatus, HashResult, ScanSummary

from app.models.scan_session import ScanSession
from app.services.export.integrity import IntegrityValidator


def _hashed(name: str, digests: dict[str, str], size: int = 100) -> HashResult:
    return HashResult(
        record=FileRecord(
            path=Path(f"C:/data/{name}"),
            relative_path=PurePosixPath(name),
            size=size,
        ),
        status=FileStatus.HASHED,
        digests=digests,
    )


def _errored(name: str, reason: str = "Permission denied") -> HashResult:
    return HashResult(
        record=FileRecord(
            path=Path(f"C:/data/{name}"),
            relative_path=PurePosixPath(name),
            size=None,
        ),
        status=FileStatus.ERROR,
        digests={},
        error=reason,
    )


class TestManifestCompleteness:
    def test_default_is_clean_baseline(self):
        """Without the flag, non-hashed files are omitted (CLI contract)."""
        results = [_hashed("a.txt", {"SHA256": "aa"}), _errored("locked.bin")]
        doc = ManifestGenerator().generate_dict(
            results, Path("C:/data"), ["SHA256"]
        )
        assert len(doc["files"]) == 1
        assert doc["files"][0]["path"] == "a.txt"
        assert "status" not in doc["files"][0]  # baseline: no status key

    def test_include_all_statuses_keeps_every_file(self):
        """The forensic mode records every discovered file with its status."""
        results = [_hashed("a.txt", {"SHA256": "aa"}), _errored("locked.bin")]
        doc = ManifestGenerator().generate_dict(
            results, Path("C:/data"), ["SHA256"], include_all_statuses=True
        )
        assert len(doc["files"]) == 2

        by_path = {f["path"]: f for f in doc["files"]}
        assert by_path["a.txt"]["status"] == "hashed"
        assert by_path["a.txt"]["hashes"] == {"SHA256": "aa"}
        # The protected file is present, with its status and empty hashes.
        assert by_path["locked.bin"]["status"] == "error"
        assert by_path["locked.bin"]["hashes"] == {}

    def test_multi_algorithm_digests_preserved(self):
        results = [
            _hashed("a.txt", {"MD5": "m", "SHA1": "s1", "SHA256": "s2", "SHA512": "s5"}),
            _errored("locked.bin"),
        ]
        doc = ManifestGenerator().generate_dict(
            results, Path("C:/data"),
            ["MD5", "SHA1", "SHA256", "SHA512"], include_all_statuses=True,
        )
        entry = {f["path"]: f for f in doc["files"]}["a.txt"]
        assert entry["hashes"] == {
            "MD5": "m", "SHA1": "s1", "SHA256": "s2", "SHA512": "s5",
        }


class TestIntegrityAcceptsForensicStates:
    def test_unhashed_entry_passes_integrity(self):
        """11 files, 1 unhashed: rendered counts equal manifest counts."""
        manifest = {
            "files": [
                {"path": f"f{i}.txt", "hashes": {"SHA256": f"d{i}"}}
                for i in range(10)
            ]
            + [{"path": "locked.bin", "status": "error", "hashes": {}}],
        }
        # Renderer emits 11 file cards, 10 hashes (the unhashed file has none).
        IntegrityValidator.assert_integrity(
            rendered_file_count=11,
            rendered_hash_count=10,
            manifest_dict=manifest,
        )  # must not raise

    def test_genuine_file_count_mismatch_still_fails(self):
        """Real inconsistency (renderer != manifest) must still be caught."""
        manifest = {"files": [{"path": "a.txt", "hashes": {"SHA256": "d"}}]}
        with pytest.raises(ValueError, match="Rendered file count"):
            IntegrityValidator.assert_integrity(
                rendered_file_count=2,
                rendered_hash_count=1,
                manifest_dict=manifest,
            )


class TestV2ExportEndToEnd:
    """The real reproduction: export a mixed-state scan through the V2 engine."""

    def _mixed_session(self) -> ScanSession:
        session = ScanSession(folder="C:/data", algorithms=["SHA256", "MD5"])
        results = [
            _hashed(f"f{i}.txt", {"SHA256": f"s{i}", "MD5": f"m{i}"}, size=10)
            for i in range(10)
        ]
        results.append(_errored("protected.bin"))  # the 11th, unhashed
        for r in results:
            session.add_result(r, r.record.size or 0)
        session.summary = ScanSummary(
            folders_scanned=1, files_discovered=11, files_hashed=10,
            files_skipped=0, errors=1, elapsed_seconds=1.0,
        )
        session.completed_at = "2026-07-20T00:00:00+00:00"
        session.started_at = "2026-07-20T00:00:00+00:00"
        return session

    def test_pdf_export_of_mixed_scan_passes_integrity(self, tmp_path):
        pytest.importorskip("reportlab")
        pytest.importorskip("pikepdf")
        from app.services.export.contracts import (
            ExportFormat, ExportMetadata, ExportRequest, ExportSource,
        )
        from app.services.export.facade import ExportFacade

        session = self._mixed_session()
        request = ExportRequest(
            session=session,
            source=ExportSource.ENTIRE_SCAN,
            format=ExportFormat.PDF,
            metadata=ExportMetadata(),
            destination=tmp_path / "report.pdf",
        )
        result = ExportFacade().export(request)

        assert result.success, f"Export failed: {result.error}"
        # 11 discovered files all rendered; integrity did not raise.
        assert result.file_count == 11
        assert request.destination.exists()
