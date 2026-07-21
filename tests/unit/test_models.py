"""Unit tests for desktop models."""

from __future__ import annotations

from folderhash.models import FileRecord, FileStatus, HashResult
from pathlib import Path

from app.models.scan_session import ScanSession, ScanSessionStatus


def _result(name: str) -> HashResult:
    rec = FileRecord(path=Path("/x") / name, relative_path=Path(name), size=10)
    return HashResult(record=rec, status=FileStatus.HASHED, digests={"SHA256": "a" * 64})


def test_scan_session_defaults():
    s = ScanSession(folder="/x", algorithms=["SHA256"])
    assert s.status is ScanSessionStatus.PENDING
    assert len(s.session_id) == 32
    assert s.processed == 0


def test_scan_session_add_result_threadsafe_counters():
    s = ScanSession(folder="/x", algorithms=["SHA256"])
    s.add_result(_result("a.txt"), 10)
    s.add_result(_result("b.txt"), 20)
    assert s.processed == 2
    assert s.bytes_processed == 30
    assert s.result_count() == 2


def test_scan_session_cancellation():
    s = ScanSession(folder="/x", algorithms=["SHA256"])
    assert not s.cancellation_requested
    s.request_cancellation()
    assert s.cancellation_requested
