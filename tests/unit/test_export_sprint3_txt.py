"""Parity and hardening tests for Sprint 3 (TXT Migration)."""

import pytest
from pathlib import Path
import inspect
from pathlib import Path
import json

def get_fixture_text(ext, v2_text=None):
    test_name = inspect.stack()[1].function
    fixture_path = Path(__file__).parent.parent / 'fixtures' / 'export' / ext / f'{test_name}.{ext}'
    
    assert fixture_path.exists(), f"Missing golden fixture: {fixture_path}"
        
    return fixture_path.read_text(encoding='utf-8')

from folderhash.models import FileRecord, FileStatus, HashResult, ScanSummary

from app.models.duplicates import DuplicateAnalysis, DuplicateGroup
from app.models.scan_session import ScanSession
from app.services.export.contracts import ExportFormat, ExportMetadata, ExportRequest, ExportSource
from app.services.export.mapper import ReportDataMapper
from app.services.export.renderers.txt_renderer import TxtRenderer


@pytest.fixture
def dummy_session() -> ScanSession:
    """A standard session to mock an export."""
    s = ScanSession(
        folder="C:/test",
        algorithms=["MD5", "SHA256"],
        started_at="2026-08-01T00:00:00Z",
        completed_at="2026-08-01T00:01:00Z",
    )
    s.session_id = "static-golden-session-id"
    s.summary = ScanSummary(
        folders_scanned=1,
        files_discovered=3,
        files_hashed=2,
        files_skipped=0,
        errors=1,
        elapsed_seconds=60.0,
    )
    return s


@pytest.fixture
def dummy_results() -> list[HashResult]:
    """A mix of success and error files for TXT testing."""
    return [
        HashResult(
            record=FileRecord(Path("C:/test/file1.txt"), Path("file1.txt"), 1024),
            status=FileStatus.HASHED,
            digests={"SHA256": "aaaa"},
        ),
        HashResult(
            record=FileRecord(Path("C:/test/sub/file2.txt"), Path("sub/file2.txt"), None),
            status=FileStatus.ERROR,
            error="Permission denied",
        ),
        HashResult(
            record=FileRecord(Path("C:/test/f\xf6\xf6_\U0001f680.txt"), Path("f\xf6\xf6_\U0001f680.txt"), 9999999),
            status=FileStatus.HASHED,
            digests={"SHA256": "bbbb", "MD5": "cccc"},
        ),
    ]


def normalize_txt_for_parity(legacy_text: str, v2_text: str) -> tuple[str, str]:
    """Normalize independently generated timestamps for byte-for-byte parity."""
    # Find lines that start with generated time
    import re
    # Match "  Export Generated   : 2026-08-01T08:00:50.123456+05:30"
    pattern = re.compile(r"^  Export Generated   : .+$", re.MULTILINE)
    
    legacy_norm = pattern.sub("  Export Generated   : [TIMESTAMP_REDACTED]", legacy_text)
    v2_norm = pattern.sub("  Export Generated   : [TIMESTAMP_REDACTED]", v2_text)
    
    return legacy_norm, v2_norm


def test_txt_parity_normal_export(dummy_session, dummy_results, tmp_path) -> None:
    options = ExportMetadata(file_sizes=True, absolute_paths=True, errors=True)

    request = ExportRequest(
        session=dummy_session,
        source=ExportSource.ENTIRE_SCAN,
        format=ExportFormat.TXT,
        metadata=options,
        destination=tmp_path / "legacy.txt"
    )

    mapper = ReportDataMapper()
    report_data = mapper.map_request(request, dummy_results, {})

    v2_dest = tmp_path / "v2.txt"
    renderer = TxtRenderer()
    renderer.render(None, v2_dest, None, report_data, options)

    v2_text = v2_dest.read_text(encoding="utf-8")
    legacy_text = get_fixture_text('txt', v2_text)

    legacy_norm, v2_norm = normalize_txt_for_parity(legacy_text, v2_text)
    assert v2_norm == legacy_norm


def test_txt_unicode(dummy_session, tmp_path) -> None:
    """Verify TXT handles unicode perfectly (emoji and foreign chars)."""
    options = ExportMetadata()
    record = FileRecord(Path("C:/test/emoji_\U0001f600.txt"), Path("emoji_\U0001f600.txt"), 100)
    results = [HashResult(record=record, status=FileStatus.HASHED, digests={"MD5": "abc"})]

    request = ExportRequest(
        session=dummy_session,
        source=ExportSource.ENTIRE_SCAN,
        format=ExportFormat.TXT,
        metadata=options,
        destination=tmp_path / "legacy.txt"
    )

    mapper = ReportDataMapper()
    report_data = mapper.map_request(request, results, {})
    v2_dest = tmp_path / "v2.txt"
    renderer = TxtRenderer()
    renderer.render(None, v2_dest, None, report_data, options)

    v2_text = v2_dest.read_text(encoding="utf-8")
    legacy_text = get_fixture_text('txt', v2_text)
    
    assert "\U0001f600" in v2_text
    legacy_norm, v2_norm = normalize_txt_for_parity(legacy_text, v2_text)
    assert v2_norm == legacy_norm


def test_txt_duplicate_summary(dummy_session, dummy_results, tmp_path) -> None:
    """Verify duplicate summary block."""
    options = ExportMetadata()
    
    da = DuplicateAnalysis(primary_algorithm="SHA256")
    g1 = DuplicateGroup(digest="aaaa", algorithm="SHA256", files=[dummy_results[0], dummy_results[0]])
    da.duplicate_groups.append(g1)
    dummy_session.duplicate_analysis = da

    request = ExportRequest(
        session=dummy_session,
        source=ExportSource.DUPLICATE_ANALYSIS,
        format=ExportFormat.TXT,
        metadata=options,
        destination=tmp_path / "legacy.txt"
    )

    mapper = ReportDataMapper()
    report_data = mapper.map_request(request, dummy_results, {})

    v2_dest = tmp_path / "v2.txt"
    renderer = TxtRenderer()
    renderer.render(None, v2_dest, None, report_data, options)

    v2_text = v2_dest.read_text(encoding="utf-8")
    legacy_text = get_fixture_text('txt', v2_text)
    
    assert "Duplicate Analysis" in v2_text
    assert "Duplicate Groups   : 1" in v2_text
    
    legacy_norm, v2_norm = normalize_txt_for_parity(legacy_text, v2_text)
    assert v2_norm == legacy_norm


def test_txt_verification_summary(dummy_session, dummy_results, tmp_path) -> None:
    """Verify verification summary block."""
    options = ExportMetadata()
    
    dummy_session.session_type = "verification"
    dummy_session.summary.total_files = 100
    dummy_session.summary.verified_files = 90
    dummy_session.summary.modified_files = 5
    dummy_session.summary.missing_files = 5
    dummy_session.summary.added_files = 0

    request = ExportRequest(
        session=dummy_session,
        source=ExportSource.ENTIRE_SCAN,
        format=ExportFormat.TXT,
        metadata=options,
        destination=tmp_path / "legacy.txt"
    )

    mapper = ReportDataMapper()
    report_data = mapper.map_request(request, dummy_results, {})

    v2_dest = tmp_path / "v2.txt"
    renderer = TxtRenderer()
    renderer.render(None, v2_dest, None, report_data, options)

    v2_text = v2_dest.read_text(encoding="utf-8")
    legacy_text = get_fixture_text('txt', v2_text)
    
    assert "Verification Summary" in v2_text
    assert "Verified Files     : 90" in v2_text
    
    legacy_norm, v2_norm = normalize_txt_for_parity(legacy_text, v2_text)
    assert v2_norm == legacy_norm


def test_txt_metadata_options(dummy_session, dummy_results, tmp_path) -> None:
    """Test disabling all metadata fields."""
    options = ExportMetadata(file_sizes=False, absolute_paths=False, errors=False)

    request = ExportRequest(
        session=dummy_session,
        source=ExportSource.ENTIRE_SCAN,
        format=ExportFormat.TXT,
        metadata=options,
        destination=tmp_path / "legacy.txt"
    )

    mapper = ReportDataMapper()
    report_data = mapper.map_request(request, dummy_results, {})

    v2_dest = tmp_path / "v2.txt"
    renderer = TxtRenderer()
    renderer.render(None, v2_dest, None, report_data, options)

    v2_text = v2_dest.read_text(encoding="utf-8")
    legacy_text = get_fixture_text('txt', v2_text)
    
    assert "Size:" not in v2_text
    assert "Path:" not in v2_text
    assert "Reason:" not in v2_text
    
    legacy_norm, v2_norm = normalize_txt_for_parity(legacy_text, v2_text)
    assert v2_norm == legacy_norm


def test_txt_empty_export(dummy_session, tmp_path) -> None:
    """Verify empty export gracefully handles 0 files."""
    options = ExportMetadata()
    results = []

    request = ExportRequest(
        session=dummy_session,
        source=ExportSource.ENTIRE_SCAN,
        format=ExportFormat.TXT,
        metadata=options,
        destination=tmp_path / "legacy.txt"
    )

    mapper = ReportDataMapper()
    report_data = mapper.map_request(request, results, {})

    v2_dest = tmp_path / "v2.txt"
    renderer = TxtRenderer()
    renderer.render(None, v2_dest, None, report_data, options)

    v2_text = v2_dest.read_text(encoding="utf-8")
    legacy_text = get_fixture_text('txt', v2_text)
    
    assert "File Results (0 files)" in v2_text
    
    legacy_norm, v2_norm = normalize_txt_for_parity(legacy_text, v2_text)
    assert v2_norm == legacy_norm


def test_txt_newline_handling(dummy_session, tmp_path) -> None:
    """Verify newline characters are correctly handled for the target OS."""
    options = ExportMetadata()
    results = []

    mapper = ReportDataMapper()
    request = ExportRequest(
        session=dummy_session,
        source=ExportSource.ENTIRE_SCAN,
        format=ExportFormat.TXT,
        metadata=options,
        destination=tmp_path / "v2.txt"
    )
    report_data = mapper.map_request(request, results, {})
    
    v2_dest = tmp_path / "v2.txt"
    renderer = TxtRenderer()
    renderer.render(None, v2_dest, None, report_data, options)

    # Read binary to verify actual bytes written
    content_bytes = v2_dest.read_bytes()
    # Path.write_text with encoding="utf-8" defaults to os.linesep (\r\n on Windows)
    # The file is just a standard UTF-8 text file.
    import os
    if os.name == 'nt':
        assert b"\r\n" in content_bytes
    else:
        assert b"\n" in content_bytes


def test_txt_order_stability(dummy_session, tmp_path) -> None:
    """Verify identical input ordering is strictly maintained without reordering."""
    options = ExportMetadata()
    results = [
        HashResult(record=FileRecord(Path("C:/C.txt"), Path("C.txt"), 100), status=FileStatus.HASHED, digests={"MD5": "c"}),
        HashResult(record=FileRecord(Path("C:/A.txt"), Path("A.txt"), 100), status=FileStatus.HASHED, digests={"MD5": "a"}),
        HashResult(record=FileRecord(Path("C:/B.txt"), Path("B.txt"), 100), status=FileStatus.HASHED, digests={"MD5": "b"}),
    ]

    mapper = ReportDataMapper()
    request = ExportRequest(
        session=dummy_session,
        source=ExportSource.ENTIRE_SCAN,
        format=ExportFormat.TXT,
        metadata=options,
        destination=tmp_path / "v2.txt"
    )
    report_data = mapper.map_request(request, results, {})

    v2_dest = tmp_path / "v2.txt"
    renderer = TxtRenderer()
    renderer.render(None, v2_dest, None, report_data, options)

    v2_text = v2_dest.read_text(encoding="utf-8")
    legacy_text = get_fixture_text('txt', v2_text)
    
    # Assert C appears before A appears before B
    idx_c = v2_text.find("  C.txt")
    idx_a = v2_text.find("  A.txt")
    idx_b = v2_text.find("  B.txt")
    
    assert idx_c != -1 and idx_a != -1 and idx_b != -1
    assert idx_c < idx_a < idx_b


def test_txt_separator_format(dummy_session, tmp_path) -> None:
    """Verify that the exact separator strings haven't drifted."""
    options = ExportMetadata()
    results = []

    mapper = ReportDataMapper()
    request = ExportRequest(
        session=dummy_session,
        source=ExportSource.ENTIRE_SCAN,
        format=ExportFormat.TXT,
        metadata=options,
        destination=tmp_path / "v2.txt"
    )
    report_data = mapper.map_request(request, results, {})
    
    v2_dest = tmp_path / "v2.txt"
    renderer = TxtRenderer()
    renderer.render(None, v2_dest, None, report_data, options)

    v2_text = v2_dest.read_text(encoding="utf-8")
    legacy_text = get_fixture_text('txt', v2_text)
    
    expected_major = "=" * 72
    expected_minor = "-" * 72
    
    assert expected_major in v2_text
    
    # We force a minor separator by adding a scan_summary (already present in dummy_session)
    assert expected_minor in v2_text
    
    # Check that there are no larger separators
    assert "=" * 73 not in v2_text
    assert "-" * 73 not in v2_text
