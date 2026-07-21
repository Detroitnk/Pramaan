"""Integration tests for cooperative scan cancellation."""

from __future__ import annotations

import time

from app.models.scan_session import ScanSessionStatus
from app.services.event_bus import EventBus
from app.services.scan_service import DesktopScanService


def _wait_for_terminal(session, timeout=15.0):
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


class TestCancellation:
    def test_cancel_running_scan(self, tmp_path):
        """Cancel a scan with enough files to make cancellation observable."""
        folder = tmp_path / "evidence"
        folder.mkdir()
        for i in range(100):
            (folder / f"file_{i:04d}.dat").write_bytes(bytes(range(256)) * 4)

        service = DesktopScanService(EventBus())
        session = service.start_scan(str(folder), ["SHA256"])

        # Wait briefly for the scan to start processing, then cancel.
        time.sleep(0.05)
        cancelled = service.cancel_scan(session.session_id)

        _wait_for_terminal(session)

        if cancelled:
            assert session.status is ScanSessionStatus.CANCELLED
            # Partial results should be preserved.
            assert session.processed <= session.total_files
        else:
            # Scan finished before cancellation took effect.
            assert session.status is ScanSessionStatus.COMPLETE

    def test_cancel_nonexistent_session(self):
        service = DesktopScanService(EventBus())
        assert service.cancel_scan("nonexistent") is False

    def test_cancel_already_complete(self, sample_tree):
        service = DesktopScanService(EventBus())
        session = service.start_scan(str(sample_tree), ["SHA256"])
        _wait_for_terminal(session)
        assert session.status is ScanSessionStatus.COMPLETE
        # Cancelling a completed scan should return False.
        assert service.cancel_scan(session.session_id) is False

    def test_cancelled_session_preserves_partial_results(self, tmp_path):
        """Ensure partial results are accessible after cancellation."""
        folder = tmp_path / "evidence"
        folder.mkdir()
        for i in range(200):
            (folder / f"file_{i:04d}.dat").write_bytes(b"x" * 1024)

        service = DesktopScanService(EventBus())
        session = service.start_scan(str(folder), ["SHA256"])

        time.sleep(0.03)
        service.cancel_scan(session.session_id)
        _wait_for_terminal(session)

        if session.status is ScanSessionStatus.CANCELLED:
            results = session.results
            assert isinstance(results, list)
            assert len(results) == session.processed

    def test_can_start_new_scan_after_cancel(self, tmp_path, sample_tree):
        """After cancellation, a new scan should start successfully."""
        folder = tmp_path / "cancel_then_rescan"
        folder.mkdir()
        for i in range(50):
            (folder / f"file_{i:04d}.dat").write_bytes(b"data")

        service = DesktopScanService(EventBus())
        session1 = service.start_scan(str(folder), ["SHA256"])
        time.sleep(0.02)
        service.cancel_scan(session1.session_id)
        _wait_for_terminal(session1)

        # Start a second scan.
        session2 = service.start_scan(str(sample_tree), ["SHA256"])
        _wait_for_terminal(session2)
        assert session2.status is ScanSessionStatus.COMPLETE
