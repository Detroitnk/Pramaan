"""Unit tests for the ExportService.

Tests all 4 format exporters, metadata inclusion/exclusion, duplicate
export, filename generation, and request validation.
"""

from __future__ import annotations

import json
from pathlib import Path, PurePosixPath

import pytest

from folderhash.models import FileRecord, FileStatus, HashResult, ScanSummary

from app.models.duplicates import DuplicateAnalysis, DuplicateGroup
from app.models.scan_session import ScanSession
from app.services.export_service import (
    ExportFormat,
    ExportMetadata,
    ExportRequest,
    ExportService,
    ExportSource,
    generate_export_filename,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _make_result(name: str, digest: str = "abc123", size: int = 1024) -> HashResult:
    """Create a minimal HashResult for testing."""
    return HashResult(
        record=FileRecord(
            path=Path(f"C:/data/{name}"),
            relative_path=PurePosixPath(name),
            size=size,
        ),
        status=FileStatus.HASHED,
        digests={"SHA256": digest},
    )


def _make_error_result(name: str) -> HashResult:
    """Create an error HashResult for testing."""
    return HashResult(
        record=FileRecord(
            path=Path(f"C:/data/{name}"),
            relative_path=PurePosixPath(name),
            size=None,
        ),
        status=FileStatus.ERROR,
        digests={},
        error="Permission denied",
    )


def _make_session(results: list[HashResult] | None = None) -> ScanSession:
    """Create a test ScanSession with some results."""
    session = ScanSession(
        folder="C:/data/test_folder",
        algorithms=["SHA256"],
    )
    if results is None:
        results = [
            _make_result("file1.txt", digest="aaa111", size=100),
            _make_result("file2.txt", digest="bbb222", size=200),
            _make_result("file3.txt", digest="aaa111", size=100),
            _make_error_result("bad.txt"),
        ]
    for r in results:
        session.add_result(r, r.record.size or 0)
    session.status = session.status  # keep PENDING for test simplicity
    session.summary = ScanSummary(
        folders_scanned=1,
        files_discovered=4,
        files_hashed=3,
        files_skipped=0,
        errors=1,
        elapsed_seconds=2.5,
    )
    session.started_at = "2026-07-13T12:00:00Z"
    session.completed_at = "2026-07-13T12:00:02Z"
    session.analyze_duplicates("SHA256")
    return session


@pytest.fixture
def service() -> ExportService:
    return ExportService()


@pytest.fixture
def session() -> ScanSession:
    return _make_session()


# ---------------------------------------------------------------------------
# TXT Export
# ---------------------------------------------------------------------------

class TestTxtExport:
    def test_basic_txt_export(self, service, session, tmp_path):
        dest = tmp_path / "output.txt"
        request = ExportRequest(
            session=session,
            source=ExportSource.ENTIRE_SCAN,
            format=ExportFormat.TXT,
            metadata=ExportMetadata(),
            destination=dest,
        )
        result = service.export(request)
        assert result.success is True
        assert result.file_path == dest
        assert result.file_count == 4  # all results including error
        assert dest.exists()

        content = dest.read_text(encoding="utf-8")
        assert "Pramaan" in content
        assert "file1.txt" in content
        assert "file2.txt" in content
        assert "bad.txt" in content
        assert "SHA256" in content

    def test_txt_includes_scan_summary(self, service, session, tmp_path):
        dest = tmp_path / "out.txt"
        request = ExportRequest(
            session=session,
            source=ExportSource.ENTIRE_SCAN,
            format=ExportFormat.TXT,
            metadata=ExportMetadata(),
            destination=dest,
        )
        service.export(request)
        content = dest.read_text(encoding="utf-8")
        assert "Scan Summary" in content
        assert "Files Hashed" in content

    def test_txt_includes_duplicate_summary(self, service, session, tmp_path):
        dest = tmp_path / "out.txt"
        request = ExportRequest(
            session=session,
            source=ExportSource.ENTIRE_SCAN,
            format=ExportFormat.TXT,
            metadata=ExportMetadata(duplicate_summary=True),
            destination=dest,
        )
        service.export(request)
        content = dest.read_text(encoding="utf-8")
        assert "Duplicate Analysis" in content
        assert "Duplicate Groups" in content


# ---------------------------------------------------------------------------
# CSV Export
# ---------------------------------------------------------------------------

class TestCsvExport:
    def test_basic_csv_export(self, service, session, tmp_path):
        dest = tmp_path / "output.csv"
        request = ExportRequest(
            session=session,
            source=ExportSource.ENTIRE_SCAN,
            format=ExportFormat.CSV,
            metadata=ExportMetadata(),
            destination=dest,
        )
        result = service.export(request)
        assert result.success is True
        assert dest.exists()

        # CSV should be readable with BOM for Excel.
        content = dest.read_text(encoding="utf-8-sig")
        lines = [l for l in content.strip().splitlines() if l.strip()]
        assert len(lines) == 5  # header + 4 results
        assert "File" in lines[0]
        assert "SHA256" in lines[0]

    def test_csv_has_all_columns(self, service, session, tmp_path):
        dest = tmp_path / "out.csv"
        request = ExportRequest(
            session=session,
            source=ExportSource.ENTIRE_SCAN,
            format=ExportFormat.CSV,
            metadata=ExportMetadata(absolute_paths=True, file_sizes=True),
            destination=dest,
        )
        service.export(request)
        content = dest.read_text(encoding="utf-8-sig")
        header = content.split("\n")[0]
        assert "Absolute Path" in header
        assert "Size (bytes)" in header
        assert "Status" in header


# ---------------------------------------------------------------------------
# JSON Export
# ---------------------------------------------------------------------------

class TestJsonExport:
    def test_basic_json_export(self, service, session, tmp_path):
        dest = tmp_path / "output.json"
        request = ExportRequest(
            session=session,
            source=ExportSource.ENTIRE_SCAN,
            format=ExportFormat.JSON,
            metadata=ExportMetadata(),
            destination=dest,
        )
        result = service.export(request)
        assert result.success is True
        assert dest.exists()

        doc = json.loads(dest.read_text(encoding="utf-8"))
        assert doc["tool"] == "Pramaan"
        assert doc["file_count"] == 4
        assert len(doc["files"]) == 4
        assert "scan" in doc

    def test_json_has_scan_metadata(self, service, session, tmp_path):
        dest = tmp_path / "out.json"
        request = ExportRequest(
            session=session,
            source=ExportSource.ENTIRE_SCAN,
            format=ExportFormat.JSON,
            metadata=ExportMetadata(),
            destination=dest,
        )
        service.export(request)
        doc = json.loads(dest.read_text(encoding="utf-8"))
        assert "scan" in doc
        scan = doc["scan"]
        assert scan["folder"] == "C:/data/test_folder"
        assert "scan_summary" in scan

    def test_json_duplicate_export(self, service, session, tmp_path):
        dest = tmp_path / "dup.json"
        request = ExportRequest(
            session=session,
            source=ExportSource.DUPLICATE_ANALYSIS,
            format=ExportFormat.JSON,
            metadata=ExportMetadata(),
            destination=dest,
        )
        result = service.export(request)
        assert result.success is True

        doc = json.loads(dest.read_text(encoding="utf-8"))
        assert "duplicate_groups" in doc
        assert len(doc["duplicate_groups"]) == 1  # files 1 & 3 share hash
        assert doc["duplicate_groups"][0]["file_count"] == 2

    def test_json_without_metadata(self, service, session, tmp_path):
        dest = tmp_path / "bare.json"
        request = ExportRequest(
            session=session,
            source=ExportSource.ENTIRE_SCAN,
            format=ExportFormat.JSON,
            metadata=ExportMetadata(
                scan_info=False, algorithms=False, timestamps=False,
                duplicate_summary=False,
            ),
            destination=dest,
        )
        service.export(request)
        doc = json.loads(dest.read_text(encoding="utf-8"))
        assert "scan" not in doc or doc["scan"] == {}


# ---------------------------------------------------------------------------
# HTML Export
# ---------------------------------------------------------------------------

class TestHtmlExport:
    def test_basic_html_export(self, service, session, tmp_path):
        dest = tmp_path / "output.html"
        request = ExportRequest(
            session=session,
            source=ExportSource.ENTIRE_SCAN,
            format=ExportFormat.HTML,
            metadata=ExportMetadata(),
            destination=dest,
        )
        result = service.export(request)
        assert result.success is True
        assert dest.exists()

        content = dest.read_text(encoding="utf-8")
        assert "<!DOCTYPE html>" in content
        assert "Pramaan" in content
        assert "file1.txt" in content
        assert "<style>" in content  # embedded CSS

    def test_html_is_self_contained(self, service, session, tmp_path):
        dest = tmp_path / "report.html"
        request = ExportRequest(
            session=session,
            source=ExportSource.ENTIRE_SCAN,
            format=ExportFormat.HTML,
            metadata=ExportMetadata(),
            destination=dest,
        )
        service.export(request)
        content = dest.read_text(encoding="utf-8")
        # No external assets (links, scripts, etc.)
        assert "link rel=" not in content.lower()
        assert '<script src=' not in content.lower()

    def test_html_duplicate_section(self, service, session, tmp_path):
        dest = tmp_path / "dup.html"
        request = ExportRequest(
            session=session,
            source=ExportSource.DUPLICATE_ANALYSIS,
            format=ExportFormat.HTML,
            metadata=ExportMetadata(),
            destination=dest,
        )
        service.export(request)
        content = dest.read_text(encoding="utf-8")
        assert "Duplicate Groups" in content


# ---------------------------------------------------------------------------
# Export Sources
# ---------------------------------------------------------------------------

class TestExportSources:
    def test_entire_scan_returns_all(self, service, session, tmp_path):
        dest = tmp_path / "all.json"
        request = ExportRequest(
            session=session,
            source=ExportSource.ENTIRE_SCAN,
            format=ExportFormat.JSON,
            metadata=ExportMetadata(),
            destination=dest,
        )
        result = service.export(request)
        doc = json.loads(dest.read_text(encoding="utf-8"))
        assert doc["file_count"] == 4

    def test_selected_files(self, service, session, tmp_path):
        dest = tmp_path / "sel.json"
        results = session.results
        request = ExportRequest(
            session=session,
            source=ExportSource.SELECTED_FILES,
            format=ExportFormat.JSON,
            metadata=ExportMetadata(),
            destination=dest,
            selected_results=[results[0]],
        )
        result = service.export(request)
        doc = json.loads(dest.read_text(encoding="utf-8"))
        assert doc["file_count"] == 1

    def test_duplicate_analysis_source(self, service, session, tmp_path):
        dest = tmp_path / "dup.json"
        request = ExportRequest(
            session=session,
            source=ExportSource.DUPLICATE_ANALYSIS,
            format=ExportFormat.JSON,
            metadata=ExportMetadata(),
            destination=dest,
        )
        result = service.export(request)
        doc = json.loads(dest.read_text(encoding="utf-8"))
        # Should only include files that are in duplicate groups.
        assert doc["file_count"] == 2  # file1 and file3 share hash

    def test_selected_group_source(self, service, session, tmp_path):
        dest = tmp_path / "grp.json"
        group = session.duplicate_analysis.duplicate_groups[0]
        request = ExportRequest(
            session=session,
            source=ExportSource.SELECTED_DUPLICATE_GROUP,
            format=ExportFormat.JSON,
            metadata=ExportMetadata(),
            destination=dest,
            selected_group=group,
        )
        result = service.export(request)
        doc = json.loads(dest.read_text(encoding="utf-8"))
        assert doc["file_count"] == 2


# ---------------------------------------------------------------------------
# Filename Generation
# ---------------------------------------------------------------------------

class TestFilenameGeneration:
    def test_generates_valid_filename(self, session):
        name = generate_export_filename(session, ExportFormat.CSV, ExportSource.ENTIRE_SCAN)
        assert name.startswith("pramaan_")
        assert name.endswith(".csv")
        assert "scan" in name

    def test_different_sources_produce_different_tags(self, session):
        csv_name = generate_export_filename(session, ExportFormat.CSV, ExportSource.ENTIRE_SCAN)
        dup_name = generate_export_filename(session, ExportFormat.CSV, ExportSource.DUPLICATE_ANALYSIS)
        assert "scan" in csv_name
        assert "duplicates" in dup_name

    def test_different_formats_produce_different_extensions(self, session):
        for fmt, ext in [
            (ExportFormat.TXT, ".txt"),
            (ExportFormat.CSV, ".csv"),
            (ExportFormat.JSON, ".json"),
            (ExportFormat.HTML, ".html"),
        ]:
            name = generate_export_filename(session, fmt, ExportSource.ENTIRE_SCAN)
            assert name.endswith(ext)


# ---------------------------------------------------------------------------
# Error Handling
# ---------------------------------------------------------------------------

class TestErrorHandling:
    def test_export_to_invalid_path_returns_failure(self, service, session):
        # Try to write to an invalid location.
        dest = Path("Z:/nonexistent/deeply/nested/output.txt")
        request = ExportRequest(
            session=session,
            source=ExportSource.ENTIRE_SCAN,
            format=ExportFormat.TXT,
            metadata=ExportMetadata(),
            destination=dest,
        )
        result = service.export(request)
        assert result.success is False
        assert result.error is not None


# ---------------------------------------------------------------------------
# ExportResult
# ---------------------------------------------------------------------------

class TestExportResult:
    def test_success_result_fields(self, service, session, tmp_path):
        dest = tmp_path / "r.csv"
        request = ExportRequest(
            session=session,
            source=ExportSource.ENTIRE_SCAN,
            format=ExportFormat.CSV,
            metadata=ExportMetadata(),
            destination=dest,
        )
        result = service.export(request)
        assert result.success is True
        assert result.file_count == 4
        assert result.file_size_bytes > 0
        assert result.format_name == "CSV"
        assert result.file_path == dest
        assert result.error is None
