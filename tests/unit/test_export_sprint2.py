"""Unit tests for ExportDialog Sprint 2 features: previous scans and multi-format export."""

from __future__ import annotations

import os
from pathlib import Path
import pytest
from PySide6.QtWidgets import QApplication

from folderhash.models import FileRecord, FileStatus, HashResult, ScanSummary
from app.models.scan_session import ScanSession
from app.models.duplicates import DuplicateAnalysis, DuplicateGroup
from app.services.export_service import ExportFormat, ExportSource, ExportResult
from app.services.session_cache_service import SessionCacheService
from app.ui.dialogs.export_dialog import ExportDialog

@pytest.fixture(autouse=True)
def mock_cache_path(tmp_path, monkeypatch):
    monkeypatch.setattr("app.platform.paths.sessions_cache_file", lambda: tmp_path / "test_cache.pkl")

@pytest.fixture(scope="module")
def qapp():
    """Ensure a QApplication is running."""
    app = QApplication.instance()
    if app is None:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        app = QApplication([])
    return app


def _make_result(name: str, digest: str = "abc123", size: int = 1024) -> HashResult:
    return HashResult(
        record=FileRecord(
            path=Path(f"C:/data/{name}"),
            relative_path=Path(name),
            size=size,
        ),
        status=FileStatus.HASHED,
        digests={"SHA256": digest},
    )


from app.models.history import ScanHistoryEntry

class MockHistoryService:
    def __init__(self, sessions):
        self.sessions = sessions
    def get_scans(self, offset, limit):
        return [ScanHistoryEntry(session_id=s.session_id, folder=s.folder) for s in self.sessions]

def test_export_dialog_scan_combo_population(qapp) -> None:
    # Set up sessions
    s1 = ScanSession(folder="C:/active_scan", algorithms=["SHA256"])
    s2 = ScanSession(folder="C:/cached_scan_1", algorithms=["MD5"])
    s3 = ScanSession(folder="C:/cached_scan_2", algorithms=["SHA1", "SHA256"])

    # Populate session cache
    cache = SessionCacheService()
    cache.add_session(s2)
    cache.add_session(s3)
    history = MockHistoryService([s1, s3, s2]) # LIFO order usually

    dialog = ExportDialog(s1, session_cache_service=cache, history_service=history)
    
    # Check that combobox exists and is populated
    assert hasattr(dialog, "_scan_combo")
    assert dialog._scan_combo.count() == 3  # [Active] + 2 cached sessions
    
    # Verify items and associated data
    assert dialog._scan_combo.itemData(0) == s1
    assert dialog._scan_combo.itemData(1) == s3
    assert dialog._scan_combo.itemData(2) == s2


def test_export_dialog_scan_selection_updates_state(qapp) -> None:
    s_active = ScanSession(folder="C:/active_scan", algorithms=["SHA256"])
    
    # s_cached has duplicates
    s_cached = ScanSession(folder="C:/cached_scan", algorithms=["MD5"])
    g = DuplicateGroup(digest="abc123", algorithm="SHA256", files=[])
    s_cached.duplicate_analysis = DuplicateAnalysis(
        duplicate_groups=[g],
        primary_algorithm="SHA256"
    )

    cache = SessionCacheService()
    cache.add_session(s_cached)
    history = MockHistoryService([s_active, s_cached])

    # Active session has selected files
    selected_res = [_make_result("file1.txt")]
    dialog = ExportDialog(
        s_active,
        selected_results=selected_res,
        session_cache_service=cache,
        history_service=history
    )

    # Initial state: active session selected
    assert dialog._session.session_id == s_active.session_id
    assert dialog._source_combo.findData(ExportSource.SELECTED_FILES) >= 0
    assert dialog._source_combo.findData(ExportSource.DUPLICATE_ANALYSIS) == -1

    # Change dropdown to cached session
    dialog._scan_combo.setCurrentIndex(1)
    
    # State should update to cached session
    assert dialog._session.session_id == s_cached.session_id
    
    # Since cached is not active, SELECTED_FILES must not be in the combo
    assert dialog._source_combo.findData(ExportSource.SELECTED_FILES) == -1
    # Since cached has duplicates, DUPLICATE_ANALYSIS must be in the combo
    assert dialog._source_combo.findData(ExportSource.DUPLICATE_ANALYSIS) >= 0


def test_export_dialog_multi_format_selection(qapp) -> None:
    session = ScanSession(folder="C:/scan", algorithms=["SHA256"])
    dialog = ExportDialog(session)

    # Default is CSV checked, others unchecked
    assert dialog._selected_formats() == [ExportFormat.CSV]

    # Check multiple formats
    dialog._format_buttons[ExportFormat.JSON].setChecked(True)
    dialog._format_buttons[ExportFormat.TXT].setChecked(True)

    assert set(dialog._selected_formats()) == {ExportFormat.CSV, ExportFormat.JSON, ExportFormat.TXT}


def test_export_dialog_multi_format_export(qapp, tmp_path) -> None:
    session = ScanSession(folder="C:/scan", algorithms=["SHA256"])
    # populate session results so it's a valid export
    session.add_result(_make_result("file.txt"), 1024)
    session.summary = ScanSummary(1, 1, 1, 0, 0, 1.0)

    dialog = ExportDialog(session, default_export_folder=str(tmp_path))
    
    # Select multiple formats: CSV, JSON, TXT
    dialog._format_buttons[ExportFormat.CSV].setChecked(True)
    dialog._format_buttons[ExportFormat.JSON].setChecked(True)
    dialog._format_buttons[ExportFormat.TXT].setChecked(True)

    # Catch signal
    emitted_results = []
    dialog.export_completed.connect(lambda r: emitted_results.append(r))

    # Execute export
    dialog._on_export()

    # Verify that multiple results were emitted as a list
    assert len(emitted_results) == 1
    results_list = emitted_results[0]
    assert isinstance(results_list, list)
    assert len(results_list) == 3
    
    # Check each result
    formats_succeeded = [r.request.format for r in results_list if (r.success and r.request)]
    assert set(formats_succeeded) == {ExportFormat.CSV, ExportFormat.JSON, ExportFormat.TXT}

    # Verify files created on disk
    files_on_disk = os.listdir(tmp_path)
    assert len(files_on_disk) == 3
    extensions = [Path(f).suffix for f in files_on_disk]
    assert set(extensions) == {".csv", ".json", ".txt"}
