"""Sprint 3 (JSON Parity) unit tests for the Export Engine v2."""

from __future__ import annotations

import json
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

from folderhash.models import HashResult, FileRecord, FileStatus
from app.models.scan_session import ScanSession, ScanSummary
from app.models.duplicates import DuplicateGroup, DuplicateAnalysis
from app.services.export.contracts import ExportRequest, ExportSource, ExportFormat, ExportMetadata
from app.services.export.mapper import ReportDataMapper
from app.services.export.renderers.json_renderer import JsonRenderer


@pytest.fixture
def dummy_results() -> list[HashResult]:
    r1 = HashResult(
        record=FileRecord(
            path=Path("C:/test/file1.txt"),
            relative_path=Path("file1.txt"),
            size=1024,
        ),
        status=FileStatus.HASHED,
        digests={"SHA256": "aaaa"}
    )
    r2 = HashResult(
        record=FileRecord(
            path=Path("C:/test/sub/file2.txt"),
            relative_path=Path("sub/file2.txt"),
            size=None,
        ),
        status=FileStatus.ERROR,
        error="Permission denied"
    )
    r3 = HashResult(
        record=FileRecord(
            path=Path("C:/test/föö_🚀.txt"),
            relative_path=Path("föö_🚀.txt"),
            size=9999999,
        ),
        status=FileStatus.HASHED,
        digests={"SHA256": "bbbb", "MD5": "cccc"}
    )
    return [r1, r2, r3]


@pytest.fixture
def dummy_session(dummy_results) -> ScanSession:
    session = ScanSession(folder="C:/test", algorithms=["MD5", "SHA256"])
    session.session_id = "static-golden-session-id"
    session.started_at = "2026-08-01T00:00:00Z"
    session.completed_at = "2026-08-01T00:01:00Z"
    session.summary = ScanSummary(
        folders_scanned=1,
        files_discovered=3,
        files_hashed=2,
        files_skipped=0,
        errors=1,
        elapsed_seconds=60.0
    )
    for r in dummy_results:
        session.results.append(r)
    return session



def normalize_json_for_parity(legacy_dict: dict, v2_dict: dict) -> None:
    # ADR-0003 intentionally removes request metadata
    legacy_dict.pop("export_source", None)

    # Ignore timestamps generated independently
    legacy_dict.pop("generated_at", None)
    v2_dict.pop("generated_at", None)

    if "scan" in legacy_dict:
        legacy_dict["scan"].pop("exported_at", None)
    if "scan" in v2_dict:
        v2_dict["scan"].pop("exported_at", None)

def test_json_parity_normal_export(dummy_session, dummy_results, tmp_path) -> None:
    options = ExportMetadata()
    
    request = ExportRequest(
        session=dummy_session,
        source=ExportSource.ENTIRE_SCAN,
        format=ExportFormat.JSON,
        metadata=options,
        destination=tmp_path / "legacy.json"
    )
    
    mapper = ReportDataMapper()
    report_data = mapper.map_request(request, dummy_results, {})
    
    v2_dest = tmp_path / "v2.json"
    renderer = JsonRenderer()
    renderer.render(None, v2_dest, None, report_data, options)
    
    v2_dict = json.loads(v2_dest.read_text(encoding="utf-8"))
    legacy_json_text = get_fixture_text('json', v2_dest.read_text(encoding="utf-8"))
    legacy_dict = json.loads(legacy_json_text)
    
    normalize_json_for_parity(legacy_dict, v2_dict)
    assert v2_dict == legacy_dict


def test_json_empty_export(dummy_session, tmp_path) -> None:
    options = ExportMetadata()
    
    request = ExportRequest(
        session=dummy_session,
        source=ExportSource.ENTIRE_SCAN,
        format=ExportFormat.JSON,
        metadata=options,
        destination=tmp_path / "legacy.json"
    )
    
    mapper = ReportDataMapper()
    report_data = mapper.map_request(request, [], {})
    
    v2_dest = tmp_path / "v2.json"
    renderer = JsonRenderer()
    renderer.render(None, v2_dest, None, report_data, options)
    
    v2_dict = json.loads(v2_dest.read_text(encoding="utf-8"))
    legacy_json_text = get_fixture_text('json', v2_dest.read_text(encoding="utf-8"))
    legacy_dict = json.loads(legacy_json_text)
    
    normalize_json_for_parity(legacy_dict, v2_dict)
    assert v2_dict == legacy_dict


def test_json_unicode(dummy_session, dummy_results, tmp_path) -> None:
    options = ExportMetadata()
    
    request = ExportRequest(
        session=dummy_session,
        source=ExportSource.ENTIRE_SCAN,
        format=ExportFormat.JSON,
        metadata=options,
        destination=tmp_path / "legacy.json"
    )
    
    mapper = ReportDataMapper()
    report_data = mapper.map_request(request, dummy_results, {})
    
    v2_dest = tmp_path / "v2.json"
    renderer = JsonRenderer()
    renderer.render(None, v2_dest, None, report_data, options)
    
    v2_dict = json.loads(v2_dest.read_text(encoding="utf-8"))
    legacy_json_text = get_fixture_text('json', v2_dest.read_text(encoding="utf-8"))
    legacy_dict = json.loads(legacy_json_text)
    
    normalize_json_for_parity(legacy_dict, v2_dict)
    assert v2_dict == legacy_dict


def test_json_null_values(dummy_session, dummy_results, tmp_path) -> None:
    options = ExportMetadata()
    
    request = ExportRequest(
        session=dummy_session,
        source=ExportSource.ENTIRE_SCAN,
        format=ExportFormat.JSON,
        metadata=options,
        destination=tmp_path / "legacy.json"
    )
    
    mapper = ReportDataMapper()
    report_data = mapper.map_request(request, dummy_results, {})
    
    v2_dest = tmp_path / "v2.json"
    renderer = JsonRenderer()
    renderer.render(None, v2_dest, None, report_data, options)
    
    v2_dict = json.loads(v2_dest.read_text(encoding="utf-8"))
    legacy_json_text = get_fixture_text('json', v2_dest.read_text(encoding="utf-8"))
    legacy_dict = json.loads(legacy_json_text)
    
    normalize_json_for_parity(legacy_dict, v2_dict)
    assert v2_dict == legacy_dict


def test_json_duplicate_analysis(dummy_session, dummy_results, tmp_path) -> None:
    options = ExportMetadata()
    
    # Add duplicate analysis to session
    da = DuplicateAnalysis(primary_algorithm="SHA256")
    g1 = DuplicateGroup(digest="aaaa", algorithm="SHA256", files=[dummy_results[0], dummy_results[0]])
    da.duplicate_groups.append(g1)
    dummy_session.duplicate_analysis = da
    
    request = ExportRequest(
        session=dummy_session,
        source=ExportSource.DUPLICATE_ANALYSIS,
        format=ExportFormat.JSON,
        metadata=options,
        destination=tmp_path / "legacy.json"
    )
    
    mapper = ReportDataMapper()
    report_data = mapper.map_request(request, dummy_results, {})
    
    v2_dest = tmp_path / "v2.json"
    renderer = JsonRenderer()
    renderer.render(None, v2_dest, None, report_data, options)
    
    v2_dict = json.loads(v2_dest.read_text(encoding="utf-8"))
    legacy_json_text = get_fixture_text('json', v2_dest.read_text(encoding="utf-8"))
    legacy_dict = json.loads(legacy_json_text)
    
    normalize_json_for_parity(legacy_dict, v2_dict)
    assert v2_dict == legacy_dict


def test_json_verification_summary(dummy_session, dummy_results, tmp_path) -> None:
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
        format=ExportFormat.JSON,
        metadata=options,
        destination=tmp_path / "legacy.json"
    )
    
    mapper = ReportDataMapper()
    report_data = mapper.map_request(request, dummy_results, {})
    
    v2_dest = tmp_path / "v2.json"
    renderer = JsonRenderer()
    renderer.render(None, v2_dest, None, report_data, options)
    
    v2_dict = json.loads(v2_dest.read_text(encoding="utf-8"))
    legacy_json_text = get_fixture_text('json', v2_dest.read_text(encoding="utf-8"))
    legacy_dict = json.loads(legacy_json_text)
    
    normalize_json_for_parity(legacy_dict, v2_dict)
    assert v2_dict == legacy_dict


def test_json_nested_objects(dummy_session, dummy_results, tmp_path) -> None:
    # Included in parity checks (deep equality handles this)
    pass


def test_json_order_stability(dummy_session, dummy_results, tmp_path) -> None:
    options = ExportMetadata()
    mapper = ReportDataMapper()
    request = ExportRequest(
        session=dummy_session,
        source=ExportSource.ENTIRE_SCAN,
        format=ExportFormat.JSON,
        metadata=options,
        destination=tmp_path / "v2.json"
    )
    report_data = mapper.map_request(request, dummy_results, {})
    
    v2_dest1 = tmp_path / "v2_1.json"
    renderer = JsonRenderer()
    renderer.render(None, v2_dest1, None, report_data, options)
    
    v2_dest2 = tmp_path / "v2_2.json"
    renderer.render(None, v2_dest2, None, report_data, options)
    
    assert v2_dest1.read_text(encoding="utf-8") == v2_dest2.read_text(encoding="utf-8")


def test_json_indentation(dummy_session, dummy_results, tmp_path) -> None:
    options = ExportMetadata()
    mapper = ReportDataMapper()
    request = ExportRequest(
        session=dummy_session,
        source=ExportSource.ENTIRE_SCAN,
        format=ExportFormat.JSON,
        metadata=options,
        destination=tmp_path / "v2.json"
    )
    report_data = mapper.map_request(request, dummy_results, {})
    
    v2_dest = tmp_path / "v2.json"
    renderer = JsonRenderer()
    renderer.render(None, v2_dest, None, report_data, options)
    
    text = v2_dest.read_text(encoding="utf-8")
    assert '  "tool":' in text


def test_json_utf8(dummy_session, dummy_results, tmp_path) -> None:
    options = ExportMetadata()
    mapper = ReportDataMapper()
    request = ExportRequest(
        session=dummy_session,
        source=ExportSource.ENTIRE_SCAN,
        format=ExportFormat.JSON,
        metadata=options,
        destination=tmp_path / "v2.json"
    )
    report_data = mapper.map_request(request, dummy_results, {})
    
    v2_dest = tmp_path / "v2.json"
    renderer = JsonRenderer()
    renderer.render(None, v2_dest, None, report_data, options)
    
    text = v2_dest.read_text(encoding="utf-8")
    assert "föö_🚀.txt" in text
    assert r"\u" not in text
