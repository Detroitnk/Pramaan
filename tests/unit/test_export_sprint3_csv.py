"""Sprint 3 (CSV Parity) unit tests for the Export Engine v2.

Verifies that the new CsvRenderer produces byte-for-byte identical output
to the legacy _export_csv method.
"""

from __future__ import annotations

import pytest
from pathlib import Path
import inspect
from pathlib import Path
import json

def get_fixture_bytes(v2_bytes):
    import inspect
    test_name = inspect.stack()[1].function
    fixture_path = Path(__file__).parent.parent / 'fixtures' / 'export' / 'csv' / f'{test_name}.csv'
    assert fixture_path.exists(), f"Missing golden fixture: {fixture_path}"
    return fixture_path.read_bytes()

def get_fixture_text(ext, v2_text=None):
    test_name = inspect.stack()[1].function
    fixture_path = Path(__file__).parent.parent / 'fixtures' / 'export' / ext / f'{test_name}.{ext}'
    
    assert fixture_path.exists(), f"Missing golden fixture: {fixture_path}"
        
    return fixture_path.read_text(encoding='utf-8')

from folderhash.models import HashResult, FileRecord, FileStatus
from app.models.scan_session import ScanSession
from app.services.export.contracts import ExportRequest, ExportSource, ExportFormat, ExportMetadata, CaseDetails
from app.services.export.mapper import ReportDataMapper
from app.services.export.renderers.csv_renderer import CsvRenderer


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
            size=None,  # test None size
        ),
        status=FileStatus.ERROR,
        error="Permission denied"
    )
    
    # Test unicode
    r3 = HashResult(
        record=FileRecord(
            path=Path("C:/test/föö_🚀.txt"),
            relative_path=Path("föö_🚀.txt"),
            size=9999999,
        ),
        status=FileStatus.HASHED,
        digests={"SHA256": "bbbb", "MD5": "cccc"}
    )

    # filename containing commas
    r4 = HashResult(
        record=FileRecord(
            path=Path("C:/test/file,name.txt"),
            relative_path=Path("file,name.txt"),
            size=2048,
        ),
        status=FileStatus.HASHED,
        digests={"SHA256": "dddd", "MD5": "eeee", "SHA1": "ffff", "SHA512": "gggg"}
    )

    # filename containing quotes
    r5 = HashResult(
        record=FileRecord(
            path=Path("C:/test/file\"name\".txt"),
            relative_path=Path("file\"name\".txt"),
            size=4096,
        ),
        status=FileStatus.HASHED,
        digests={"SHA256": "hhhh"}
    )

    # filename containing leading/trailing spaces
    r6 = HashResult(
        record=FileRecord(
            path=Path("C:/test/  spaced  .txt"),
            relative_path=Path("  spaced  .txt"),
            size=8192,
        ),
        status=FileStatus.HASHED,
        digests={"MD5": "iiii"}
    )

    # filename containing very long paths
    long_name = "a" * 300 + ".txt"
    r7 = HashResult(
        record=FileRecord(
            path=Path(f"C:/test/{long_name}"),
            relative_path=Path(long_name),
            size=16384,
        ),
        status=FileStatus.HASHED,
        digests={"SHA512": "jjjj"}
    )

    # error messages containing commas and quotes
    r8 = HashResult(
        record=FileRecord(
            path=Path("C:/test/error1.txt"),
            relative_path=Path("error1.txt"),
            size=None,
        ),
        status=FileStatus.ERROR,
        error="Error: access denied, code 5, for user \"admin\""
    )

    # error messages containing embedded newlines
    r9 = HashResult(
        record=FileRecord(
            path=Path("C:/test/error2.txt"),
            relative_path=Path("error2.txt"),
            size=None,
        ),
        status=FileStatus.ERROR,
        error="Failed:\nPermission Denied\nContact Admin"
    )

    # empty string error (edge case)
    r10 = HashResult(
        record=FileRecord(
            path=Path("C:/test/error3.txt"),
            relative_path=Path("error3.txt"),
            size=None,
        ),
        status=FileStatus.ERROR,
        error=""
    )

    # duplicate rows (same exact data as r1)
    r11 = HashResult(
        record=FileRecord(
            path=Path("C:/test/file1_dup.txt"),
            relative_path=Path("file1_dup.txt"),
            size=1024,
        ),
        status=FileStatus.HASHED,
        digests={"SHA256": "aaaa"}
    )

    return [r1, r2, r3, r4, r5, r6, r7, r8, r9, r10, r11]


@pytest.fixture
def dummy_session(dummy_results) -> ScanSession:
    session = ScanSession(folder="C:/test", algorithms=["MD5", "SHA1", "SHA256", "SHA512"])
    for r in dummy_results:
        session.results.append(r)
    return session


def test_csv_parity_all_options(dummy_session, dummy_results, tmp_path) -> None:
    # 1. Setup options
    options = ExportMetadata()  # All true
    
    # 2. V1 Legacy Engine
    request = ExportRequest(
        session=dummy_session,
        source=ExportSource.ENTIRE_SCAN,
        format=ExportFormat.CSV,
        metadata=options,
        destination=tmp_path / "legacy.csv"
    )
    legacy_dest = tmp_path / "legacy.csv"
    
    # 3. V2 Renderer
    mapper = ReportDataMapper()
    report_data = mapper.map_request(request, dummy_results, {})
    
    v2_dest = tmp_path / "v2.csv"
    renderer = CsvRenderer()
    renderer.render(None, v2_dest, None, report_data, options)
    
    v2_bytes = v2_dest.read_bytes()
    legacy_bytes = get_fixture_bytes(v2_bytes)
    legacy_csv_text = legacy_bytes.decode("utf-8-sig")
    
    assert v2_bytes == legacy_bytes


def test_csv_parity_no_options(dummy_session, dummy_results, tmp_path) -> None:
    # 1. Setup options
    options = ExportMetadata(
        relative_paths=False,
        absolute_paths=False,
        file_sizes=False,
        errors=False,
        scan_info=False,
        algorithms=False,
        timestamps=False,
        duplicate_summary=False,
        warnings=False
    )
    
    request = ExportRequest(
        session=dummy_session,
        source=ExportSource.ENTIRE_SCAN,
        format=ExportFormat.CSV,
        metadata=options,
        destination=tmp_path / "legacy.csv"
    )
    legacy_dest = tmp_path / "legacy.csv"
    
    mapper = ReportDataMapper()
    report_data = mapper.map_request(request, dummy_results, {})
    
    v2_dest = tmp_path / "v2.csv"
    renderer = CsvRenderer()
    renderer.render(None, v2_dest, None, report_data, options)
    
    v2_bytes = v2_dest.read_bytes()
    legacy_bytes = get_fixture_bytes(v2_bytes)
    legacy_csv_text = legacy_bytes.decode("utf-8-sig")
    
    assert v2_bytes == legacy_bytes


def test_csv_empty_export(dummy_session, tmp_path) -> None:
    # Ensure it works when there are zero results
    options = ExportMetadata()
    
    request = ExportRequest(
        session=dummy_session,
        source=ExportSource.ENTIRE_SCAN,
        format=ExportFormat.CSV,
        metadata=options,
        destination=tmp_path / "legacy.csv"
    )
    legacy_dest = tmp_path / "legacy.csv"
    
    mapper = ReportDataMapper()
    report_data = mapper.map_request(request, [], {})
    # Manually clear the results for the mock mapping
    report_data.file_records.clear()
    
    v2_dest = tmp_path / "v2.csv"
    renderer = CsvRenderer()
    renderer.render(None, v2_dest, None, report_data, options)
    
    v2_bytes = v2_dest.read_bytes()
    legacy_bytes = get_fixture_bytes(v2_bytes)
    legacy_csv_text = legacy_bytes.decode("utf-8-sig")
    
    assert v2_bytes == legacy_bytes
