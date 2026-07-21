"""Integration test: full scan pipeline through the service layer.

Drives ``DesktopScanService`` end-to-end with a synchronous event bus and
verifies that the digests it produces are identical to computing them directly
with ``hashlib`` -- i.e. the desktop layer reuses the engine and adds no error.
"""

from __future__ import annotations

import hashlib
import time

from folderhash.models import FileStatus

from app.models.scan_session import ScanSessionStatus
from app.services.event_bus import EventBus
from app.services.scan_service import DesktopScanService


def _wait_for_terminal(session, timeout=10.0):
    deadline = time.time() + timeout
    terminal = {
        ScanSessionStatus.COMPLETE,
        ScanSessionStatus.ERROR,
        ScanSessionStatus.CANCELLED,
    }
    while time.time() < deadline:
        if session.status in terminal:
            return
        time.sleep(0.02)
    raise AssertionError(f"scan did not finish; status={session.status}")


def test_scan_matches_hashlib(sample_tree):
    service = DesktopScanService(EventBus())
    progress = []
    completed = {}

    session = service.start_scan(
        str(sample_tree),
        ["SHA256", "MD5"],
        on_progress=progress.append,
        on_complete=lambda s: completed.setdefault("s", s),
    )
    _wait_for_terminal(session)

    assert session.status is ScanSessionStatus.COMPLETE
    assert session.total_files == 3
    assert session.summary.files_hashed == 3
    assert len(progress) == 3
    assert progress[-1].percentage == 100.0

    # Verify each digest against hashlib directly.
    for result in session.results:
        assert result.status is FileStatus.HASHED
        raw = result.record.path.read_bytes()
        assert result.digests["SHA256"] == hashlib.sha256(raw).hexdigest()
        assert result.digests["MD5"] == hashlib.md5(raw).hexdigest()


def test_scan_parallel_matches_hashlib(sample_tree):
    """SET-004: multi-worker hashing produces identical digests and counts."""
    service = DesktopScanService(EventBus())
    session = service.start_scan(str(sample_tree), ["SHA256", "MD5"], max_workers=4)
    _wait_for_terminal(session)

    assert session.status is ScanSessionStatus.COMPLETE
    assert session.total_files == 3
    assert session.summary.files_hashed == 3
    assert len(session.results) == 3
    for result in session.results:
        assert result.status is FileStatus.HASHED
        raw = result.record.path.read_bytes()
        assert result.digests["SHA256"] == hashlib.sha256(raw).hexdigest()
        assert result.digests["MD5"] == hashlib.md5(raw).hexdigest()


def test_scan_rejects_concurrent(sample_tree):
    import pytest

    service = DesktopScanService(EventBus())
    session = service.start_scan(str(sample_tree), ["SHA256"])
    # A second scan while one is (possibly) running should raise if still active.
    try:
        if service.is_scanning():
            with pytest.raises(RuntimeError):
                service.start_scan(str(sample_tree), ["SHA256"])
    finally:
        _wait_for_terminal(session)


def test_scan_invalid_folder_emits_error():
    service = DesktopScanService(EventBus())
    errors = []
    session = service.start_scan(
        "/definitely/not/a/real/folder/xyz",
        ["SHA256"],
        on_error=errors.append,
    )
    _wait_for_terminal(session)
    assert session.status is ScanSessionStatus.ERROR
    assert errors
