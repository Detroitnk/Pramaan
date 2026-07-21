"""Integration tests for filesystem edge cases.

Tests that the scan pipeline handles unusual filesystem conditions correctly:
empty folders, Unicode paths, deeply nested trees, and large file counts.
"""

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


class TestEmptyFolder:
    def test_empty_folder_completes(self, tmp_path):
        empty = tmp_path / "empty"
        empty.mkdir()
        service = DesktopScanService(EventBus())
        session = service.start_scan(str(empty), ["SHA256"])
        _wait_for_terminal(session)
        assert session.status is ScanSessionStatus.COMPLETE
        assert session.total_files == 0


class TestUnicodePaths:
    def test_unicode_filename(self, tmp_path):
        folder = tmp_path / "evidence"
        folder.mkdir()
        (folder / "données_français.txt").write_bytes(b"bonjour")
        (folder / "日本語ファイル.txt").write_bytes(b"hello")
        (folder / "файл_русский.txt").write_bytes(b"privet")

        service = DesktopScanService(EventBus())
        session = service.start_scan(str(folder), ["SHA256"])
        _wait_for_terminal(session)
        assert session.status is ScanSessionStatus.COMPLETE
        assert session.total_files == 3
        assert session.summary.files_hashed == 3

    def test_unicode_folder_name(self, tmp_path):
        folder = tmp_path / "证据文件夹"
        folder.mkdir()
        (folder / "file.txt").write_bytes(b"content")

        service = DesktopScanService(EventBus())
        session = service.start_scan(str(folder), ["SHA256"])
        _wait_for_terminal(session)
        assert session.status is ScanSessionStatus.COMPLETE
        assert session.total_files == 1


class TestDeepNesting:
    def test_deeply_nested_files(self, tmp_path):
        folder = tmp_path / "deep"
        current = folder
        for i in range(10):
            current = current / f"level_{i}"
        current.mkdir(parents=True)
        (current / "deep_file.txt").write_bytes(b"deep content")

        service = DesktopScanService(EventBus())
        session = service.start_scan(str(folder), ["SHA256"])
        _wait_for_terminal(session)
        assert session.status is ScanSessionStatus.COMPLETE
        assert session.total_files == 1


class TestManyFiles:
    def test_many_small_files(self, tmp_path):
        folder = tmp_path / "many"
        folder.mkdir()
        for i in range(50):
            (folder / f"file_{i:04d}.dat").write_bytes(f"content_{i}".encode())

        service = DesktopScanService(EventBus())
        progress_events = []
        session = service.start_scan(
            str(folder),
            ["SHA256"],
            on_progress=progress_events.append,
        )
        _wait_for_terminal(session)
        assert session.status is ScanSessionStatus.COMPLETE
        assert session.total_files == 50
        assert session.summary.files_hashed == 50
        assert len(progress_events) == 50
        assert progress_events[-1].percentage == 100.0


class TestDuplicateFilenames:
    def test_same_name_different_dirs(self, tmp_path):
        folder = tmp_path / "evidence"
        (folder / "a").mkdir(parents=True)
        (folder / "b").mkdir(parents=True)
        (folder / "a" / "data.txt").write_bytes(b"content a")
        (folder / "b" / "data.txt").write_bytes(b"content b")

        service = DesktopScanService(EventBus())
        session = service.start_scan(str(folder), ["SHA256"])
        _wait_for_terminal(session)
        assert session.status is ScanSessionStatus.COMPLETE
        assert session.total_files == 2
        # Digests should differ because content differs.
        digests = [r.digests["SHA256"] for r in session.results]
        assert len(set(digests)) == 2


class TestZeroByteFiles:
    def test_empty_files_hashed(self, tmp_path):
        folder = tmp_path / "empty_files"
        folder.mkdir()
        (folder / "empty.txt").write_bytes(b"")

        service = DesktopScanService(EventBus())
        session = service.start_scan(str(folder), ["SHA256"])
        _wait_for_terminal(session)
        assert session.status is ScanSessionStatus.COMPLETE
        assert session.total_files == 1
        # Empty file should have the well-known empty-SHA256 digest.
        import hashlib
        expected = hashlib.sha256(b"").hexdigest()
        assert session.results[0].digests["SHA256"] == expected
