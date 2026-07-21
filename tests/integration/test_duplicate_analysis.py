"""Integration tests for duplicate analysis in scan sessions."""

from __future__ import annotations

from app.models.scan_session import ScanSession, ScanSessionStatus
from folderhash.models import FileRecord, FileStatus, HashResult
from pathlib import Path


class TestScanSessionDuplicateAnalysis:
    def test_analyze_duplicates_empty_results(self):
        session = ScanSession(folder="C:/test", algorithms=["SHA256"])
        session.analyze_duplicates()
        assert session.duplicate_analysis is not None
        assert session.duplicate_analysis.is_empty()

    def test_analyze_duplicates_single_file(self):
        session = ScanSession(folder="C:/test", algorithms=["SHA256"])
        record = FileRecord(path=Path("C:/file.txt"), relative_path=Path("file.txt"), size=100)
        result = HashResult(record=record, status=FileStatus.HASHED, digests={"SHA256": "abc123"})
        session.add_result(result, 100)
        session.analyze_duplicates()
        assert session.duplicate_analysis is not None
        assert session.duplicate_analysis.is_empty()  # Single file is not a duplicate

    def test_analyze_duplicates_finds_duplicates(self):
        session = ScanSession(folder="C:/test", algorithms=["SHA256"])
        # Add 3 files with the same hash
        for i in range(3):
            record = FileRecord(
                path=Path(f"C:/file{i}.txt"),
                relative_path=Path(f"file{i}.txt"),
                size=100
            )
            result = HashResult(
                record=record,
                status=FileStatus.HASHED,
                digests={"SHA256": "abc123"}
            )
            session.add_result(result, 100)

        session.analyze_duplicates()
        assert session.duplicate_analysis is not None
        assert not session.duplicate_analysis.is_empty()
        assert session.duplicate_analysis.duplicate_group_count == 1
        assert session.duplicate_analysis.duplicate_file_count == 3
        assert session.duplicate_analysis.total_wasted_space == 200  # 2 redundant copies

    def test_analyze_duplicates_multiple_groups(self):
        session = ScanSession(folder="C:/test", algorithms=["SHA256"])
        # Group 1: 2 files with hash "aaa"
        for i in range(2):
            record = FileRecord(
                path=Path(f"C:/aaa{i}.txt"),
                relative_path=Path(f"aaa{i}.txt"),
                size=50
            )
            result = HashResult(
                record=record,
                status=FileStatus.HASHED,
                digests={"SHA256": "aaa"}
            )
            session.add_result(result, 50)

        # Group 2: 3 files with hash "bbb"
        for i in range(3):
            record = FileRecord(
                path=Path(f"C:/bbb{i}.txt"),
                relative_path=Path(f"bbb{i}.txt"),
                size=100
            )
            result = HashResult(
                record=record,
                status=FileStatus.HASHED,
                digests={"SHA256": "bbb"}
            )
            session.add_result(result, 100)

        # Single file with hash "ccc" (should not appear)
        record = FileRecord(
            path=Path("C:/ccc.txt"),
            relative_path=Path("ccc.txt"),
            size=75
        )
        result = HashResult(
            record=record,
            status=FileStatus.HASHED,
            digests={"SHA256": "ccc"}
        )
        session.add_result(result, 75)

        session.analyze_duplicates()
        assert session.duplicate_analysis is not None
        assert session.duplicate_analysis.duplicate_group_count == 2
        assert session.duplicate_analysis.duplicate_file_count == 5
        # Waste: group1 = 50, group2 = 200
        assert session.duplicate_analysis.total_wasted_space == 250

    def test_analyze_duplicates_skips_errors(self):
        session = ScanSession(folder="C:/test", algorithms=["SHA256"])
        # Add an error result
        record = FileRecord(
            path=Path("C:/error.txt"),
            relative_path=Path("error.txt"),
            size=None
        )
        result = HashResult(
            record=record,
            status=FileStatus.ERROR,
            digests={},
            error="Permission denied"
        )
        session.add_result(result, 0)

        # Add duplicate files (different hash)
        for i in range(2):
            record = FileRecord(
                path=Path(f"C:/file{i}.txt"),
                relative_path=Path(f"file{i}.txt"),
                size=100
            )
            result = HashResult(
                record=record,
                status=FileStatus.HASHED,
                digests={"SHA256": "abc"}
            )
            session.add_result(result, 100)

        session.analyze_duplicates()
        assert session.duplicate_analysis is not None
        assert session.duplicate_analysis.duplicate_group_count == 1
        assert session.duplicate_analysis.duplicate_file_count == 2

    def test_analyze_duplicates_sorted_by_waste(self):
        session = ScanSession(folder="C:/test", algorithms=["SHA256"])
        # Group 1: 2 small files (waste = 10)
        for i in range(2):
            record = FileRecord(Path(f"C:/small{i}"), Path(f"small{i}"), 10)
            result = HashResult(record=record, status=FileStatus.HASHED, digests={"SHA256": "aaa"})
            session.add_result(result, 10)

        # Group 2: 3 large files (waste = 400)
        for i in range(3):
            record = FileRecord(Path(f"C:/large{i}"), Path(f"large{i}"), 200)
            result = HashResult(record=record, status=FileStatus.HASHED, digests={"SHA256": "bbb"})
            session.add_result(result, 200)

        session.analyze_duplicates()
        assert session.duplicate_analysis is not None
        assert session.duplicate_analysis.duplicate_groups[0].wasted_space == 400  # Largest first
        assert session.duplicate_analysis.duplicate_groups[1].wasted_space == 10
