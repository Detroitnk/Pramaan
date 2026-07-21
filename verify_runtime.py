"""Runtime verification script for critical Export Center workflows.

Tests every workflow programmatically by constructing real objects,
simulating user interactions, and verifying correctness.
"""

import os
import sys
import traceback
import tempfile
from pathlib import Path
from unittest.mock import patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"

# Make imports work
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

# Monkey-patch the sessions_cache_file before any import touches it
_TMP_CACHE = Path(tempfile.mkdtemp(prefix="fh_verify_cache_")) / "test_cache.pkl"
import app.platform.paths as _paths_mod
_original_cache_file = _paths_mod.sessions_cache_file
_paths_mod.sessions_cache_file = lambda: _TMP_CACHE

from PySide6.QtWidgets import QApplication

app = QApplication.instance()
if app is None:
    app = QApplication([])

from folderhash.models import FileRecord, FileStatus, HashResult, ScanSummary
from app.models.scan_session import ScanSession
from app.models.duplicates import DuplicateAnalysis, DuplicateGroup
from app.services.export_service import ExportFormat, ExportSource, ExportService, ExportResult
from app.services.session_cache_service import SessionCacheService
from app.ui.dialogs.export_dialog import ExportDialog
from app.ui.dialogs.export_panels import SelectedFilesPanel, FilterPanel, DuplicateGroupPanel
from app.models.export_session import ExportSession
from app.ui.components.data_table import DataTable


PASS = 0
FAIL = 0
ISSUES = []


def test(name, func):
    global PASS, FAIL
    try:
        func()
        PASS += 1
        print(f"  [PASS] {name}")
    except Exception as e:
        FAIL += 1
        tb = traceback.format_exc()
        ISSUES.append((name, str(e), tb))
        print(f"  [FAIL] {name}: {e}")


# =============================================================================
# Test Data Fixtures
# =============================================================================

def _make_result(name, digest="abc123", size=1024, algo="SHA256"):
    return HashResult(
        record=FileRecord(
            path=Path(f"C:/test_scan/{name}"),
            relative_path=Path(name),
            size=size,
        ),
        status=FileStatus.HASHED,
        digests={algo: digest},
    )


def _make_session_with_results():
    session = ScanSession(folder="C:/test_scan", algorithms=["SHA256"])
    results = [
        _make_result("file1.txt", "aaa111", 1024),
        _make_result("file2.txt", "bbb222", 2048),
        _make_result("file3.txt", "aaa111", 512),   # duplicate of file1
        _make_result("file4.txt", "ccc333", 4096),
        _make_result("subdir/file5.txt", "ddd444", 8192),
    ]
    for r in results:
        session.add_result(r, r.record.size)
    session.summary = ScanSummary(2, 5, 5, 0, 0, 1.5)

    # Add duplicate analysis
    dup_group = DuplicateGroup(
        digest="aaa111",
        algorithm="SHA256",
        files=[results[0], results[2]],  # file1 and file3 share digest
    )
    session.duplicate_analysis = DuplicateAnalysis(
        duplicate_groups=[dup_group],
        primary_algorithm="SHA256",
    )
    return session, results


def _make_tmp_dir():
    return Path(tempfile.mkdtemp(prefix="fh_verify_"))


def _fresh_cache():
    """Return a fresh SessionCacheService with no disk state."""
    _TMP_CACHE.unlink(missing_ok=True)
    return SessionCacheService()


# =============================================================================
# Workflow 1: ExportSession model correctness
# =============================================================================

def test_export_session():
    print("\n=== Workflow: ExportSession Model ===")

    session, results = _make_session_with_results()
    es = ExportSession(session)

    def entire_scan():
        es.active_source = ExportSource.ENTIRE_SCAN
        preview = es.get_results_for_preview()
        assert len(preview) == 5, f"Expected 5, got {len(preview)}"

    def duplicate_analysis():
        es.active_source = ExportSource.DUPLICATE_ANALYSIS
        preview = es.get_results_for_preview()
        assert len(preview) == 5, f"Expected 5, got {len(preview)}"

    def selected_files():
        es.active_source = ExportSource.SELECTED_FILES
        es.selected_files = {str(results[0].record.path), str(results[1].record.path)}
        preview = es.get_results_for_preview()
        assert len(preview) == 2, f"Expected 2, got {len(preview)}"

    def selected_files_empty():
        es.active_source = ExportSource.SELECTED_FILES
        es.selected_files = set()
        preview = es.get_results_for_preview()
        assert len(preview) == 5, f"Expected 5 (all), got {len(preview)}"

    def filtered_results():
        es.active_source = ExportSource.FILTERED_RESULTS
        es.filter_text = "file1"
        preview = es.get_results_for_preview()
        assert len(preview) == 1, f"Expected 1, got {len(preview)}"

    def filtered_empty():
        es.active_source = ExportSource.FILTERED_RESULTS
        es.filter_text = ""
        preview = es.get_results_for_preview()
        assert len(preview) == 5, f"Expected 5 (all), got {len(preview)}"

    def selected_dup_group():
        es.active_source = ExportSource.SELECTED_DUPLICATE_GROUP
        es.selected_group_id = "aaa111"
        preview = es.get_results_for_preview()
        assert len(preview) == 2, f"Expected 2 (dup group), got {len(preview)}"

    def selected_dup_group_invalid():
        es.active_source = ExportSource.SELECTED_DUPLICATE_GROUP
        es.selected_group_id = "nonexistent_digest"
        preview = es.get_results_for_preview()
        assert len(preview) == 0, f"Expected 0, got {len(preview)}"

    test("Entire Scan preview", entire_scan)
    test("Duplicate Analysis preview", duplicate_analysis)
    test("Selected Files preview", selected_files)
    test("Selected Files empty defaults to all", selected_files_empty)
    test("Filtered Results preview", filtered_results)
    test("Filtered empty defaults to all", filtered_empty)
    test("Selected Duplicate Group preview", selected_dup_group)
    test("Invalid Duplicate Group returns empty", selected_dup_group_invalid)


# =============================================================================
# Workflow 2: ExportDialog construction (no crash)
# =============================================================================

def test_export_dialog_construction():
    print("\n=== Workflow: ExportDialog Construction ===")

    session, results = _make_session_with_results()
    tmp = _make_tmp_dir()

    def basic_construction():
        dialog = ExportDialog(session, default_export_folder=str(tmp))
        assert dialog._session.session_id == session.session_id
        assert dialog._export_session is not None
        dialog.close()

    def with_selected_results():
        dialog = ExportDialog(
            session,
            default_export_folder=str(tmp),
            selected_results=[results[0], results[1]],
        )
        assert len(dialog._export_session.selected_files) == 2
        dialog.close()

    def with_selected_group():
        dup_group = session.duplicate_analysis.duplicate_groups[0]
        dialog = ExportDialog(
            session,
            default_export_folder=str(tmp),
            selected_group=dup_group,
        )
        assert dialog._export_session.selected_group_id == "aaa111"
        dialog.close()

    def with_session_cache():
        cache = _fresh_cache()

        s2 = ScanSession(folder="C:/other_scan", algorithms=["MD5"])
        s2.add_result(_make_result("a.txt", algo="MD5"), 100)
        s2.summary = ScanSummary(1, 1, 1, 0, 0, 0.5)
        cache.add_session(s2)

        dialog = ExportDialog(
            session,
            default_export_folder=str(tmp),
            session_cache_service=cache,
        )
        assert dialog._scan_combo.count() == 2, f"Expected 2 items, got {dialog._scan_combo.count()}"
        dialog.close()

    test("Basic construction", basic_construction)
    test("With selected results", with_selected_results)
    test("With selected duplicate group", with_selected_group)
    test("With session cache", with_session_cache)


# =============================================================================
# Workflow 3: Source dropdown population
# =============================================================================

def test_source_combo_population():
    print("\n=== Workflow: Source Dropdown Population ===")

    session, results = _make_session_with_results()
    tmp = _make_tmp_dir()

    def active_session_has_all_sources():
        dialog = ExportDialog(session, default_export_folder=str(tmp))
        combo = dialog._source_combo
        sources = [combo.itemData(i) for i in range(combo.count())]
        assert ExportSource.ENTIRE_SCAN in sources
        assert ExportSource.DUPLICATE_ANALYSIS in sources
        assert ExportSource.SELECTED_FILES in sources
        assert ExportSource.SELECTED_DUPLICATE_GROUP in sources
        assert ExportSource.FILTERED_RESULTS in sources
        dialog.close()

    def cached_session_only_available_sources():
        cache = _fresh_cache()
        s2 = ScanSession(folder="C:/cached", algorithms=["SHA256"])
        s2.add_result(_make_result("x.txt"), 100)
        s2.summary = ScanSummary(1, 1, 1, 0, 0, 0.5)
        cache.add_session(s2)

        dialog = ExportDialog(session, default_export_folder=str(tmp), session_cache_service=cache)
        # Switch to cached session
        dialog._scan_combo.setCurrentIndex(1)
        combo = dialog._source_combo
        sources = [combo.itemData(i) for i in range(combo.count())]
        assert ExportSource.ENTIRE_SCAN in sources
        assert ExportSource.SELECTED_FILES not in sources
        assert ExportSource.FILTERED_RESULTS not in sources
        assert ExportSource.DUPLICATE_ANALYSIS not in sources
        dialog.close()

    test("Active session has all sources", active_session_has_all_sources)
    test("Cached session only available sources", cached_session_only_available_sources)


# =============================================================================
# Workflow 4: SelectedFilesPanel
# =============================================================================

def test_selected_files_panel():
    print("\n=== Workflow: SelectedFilesPanel ===")

    session, results = _make_session_with_results()
    es = ExportSession(session)

    def panel_construction():
        panel = SelectedFilesPanel(es)
        assert panel._model.rowCount() == 5
        assert panel._model.columnCount() == 5  # checkbox, name, path, size, SHA256

    def select_all():
        panel = SelectedFilesPanel(es)
        panel._model.set_all_checked(True)
        paths = panel._model.get_selected_paths()
        assert len(paths) == 5

    def clear_selection():
        panel = SelectedFilesPanel(es)
        panel._model.set_all_checked(False)
        paths = panel._model.get_selected_paths()
        assert len(paths) == 0

    def model_data_access():
        panel = SelectedFilesPanel(es)
        model = panel._model
        idx = model.index(0, 1)
        name = model.data(idx)
        assert name is not None, "File name should not be None"
        idx = model.index(0, 2)
        path = model.data(idx)
        assert path is not None, "Relative path should not be None"
        idx = model.index(0, 3)
        size = model.data(idx)
        assert size is not None, "Size should not be None"
        idx = model.index(0, 4)
        digest = model.data(idx)
        assert digest is not None, "Digest should not be None"

    test("Panel construction", panel_construction)
    test("Select all files", select_all)
    test("Clear selection", clear_selection)
    test("Model data access (no AttributeError)", model_data_access)


# =============================================================================
# Workflow 5: DuplicateGroupPanel
# =============================================================================

def test_duplicate_group_panel():
    print("\n=== Workflow: DuplicateGroupPanel ===")

    session, results = _make_session_with_results()
    es = ExportSession(session)

    def panel_construction():
        panel = DuplicateGroupPanel(es)
        assert panel.list.count() == 1

    def group_selection():
        panel = DuplicateGroupPanel(es)
        panel.list.setCurrentRow(0)
        assert es.selected_group_id == "aaa111"

    def group_label_correct():
        panel = DuplicateGroupPanel(es)
        item = panel.list.item(0)
        assert "2 Files" in item.text(), f"Expected '2 Files' in '{item.text()}'"

    test("Panel construction", panel_construction)
    test("Group selection sets digest ID", group_selection)
    test("Group label shows correct file count", group_label_correct)


# =============================================================================
# Workflow 6: FilterPanel
# =============================================================================

def test_filter_panel():
    print("\n=== Workflow: FilterPanel ===")

    session, results = _make_session_with_results()
    es = ExportSession(session)

    def panel_construction():
        panel = FilterPanel(es)
        assert panel._search is not None

    def filter_updates_session():
        panel = FilterPanel(es)
        panel._search.setText("file1")
        assert es.filter_text == "file1"

    test("Panel construction", panel_construction)
    test("Filter text updates session", filter_updates_session)


# =============================================================================
# Workflow 7: Export execution (each test gets a fresh dialog)
# =============================================================================

def test_export_execution():
    print("\n=== Workflow: Export Execution ===")

    session, results = _make_session_with_results()

    def _fresh_dialog(tmp, **kwargs):
        """Create a fresh dialog with only CSV checked by default."""
        dialog = ExportDialog(session, default_export_folder=str(tmp), **kwargs)
        # Reset: uncheck all formats, then check only what's needed
        for btn in dialog._format_buttons.values():
            btn.setChecked(False)
        return dialog

    def export_entire_scan():
        tmp = _make_tmp_dir()
        dialog = _fresh_dialog(tmp)
        idx = dialog._source_combo.findData(ExportSource.ENTIRE_SCAN)
        dialog._source_combo.setCurrentIndex(idx)
        dialog._format_buttons[ExportFormat.CSV].setChecked(True)
        emitted = []
        dialog.export_completed.connect(lambda r: emitted.append(r))
        dialog._on_export()
        assert len(emitted) == 1
        result = emitted[0]
        assert isinstance(result, ExportResult), f"Expected ExportResult, got {type(result)}"
        assert result.success, f"Export failed: {result.error}"
        assert result.file_path.exists(), f"File not created: {result.file_path}"
        dialog.close()

    def export_selected_files():
        tmp = _make_tmp_dir()
        dialog = _fresh_dialog(tmp, selected_results=[results[0], results[1]])
        idx = dialog._source_combo.findData(ExportSource.SELECTED_FILES)
        dialog._source_combo.setCurrentIndex(idx)
        dialog._format_buttons[ExportFormat.CSV].setChecked(True)
        emitted = []
        dialog.export_completed.connect(lambda r: emitted.append(r))
        dialog._on_export()
        assert len(emitted) == 1
        result = emitted[0]
        assert isinstance(result, ExportResult)
        assert result.success, f"Export failed: {result.error}"
        dialog.close()

    def export_duplicate_analysis():
        tmp = _make_tmp_dir()
        dialog = _fresh_dialog(tmp)
        idx = dialog._source_combo.findData(ExportSource.DUPLICATE_ANALYSIS)
        dialog._source_combo.setCurrentIndex(idx)
        dialog._format_buttons[ExportFormat.CSV].setChecked(True)
        emitted = []
        dialog.export_completed.connect(lambda r: emitted.append(r))
        dialog._on_export()
        assert len(emitted) == 1
        result = emitted[0]
        assert isinstance(result, ExportResult)
        assert result.success, f"Export failed: {result.error}"
        dialog.close()

    def export_selected_duplicate_group():
        tmp = _make_tmp_dir()
        dup_group = session.duplicate_analysis.duplicate_groups[0]
        dialog = _fresh_dialog(tmp, selected_group=dup_group)
        idx = dialog._source_combo.findData(ExportSource.SELECTED_DUPLICATE_GROUP)
        dialog._source_combo.setCurrentIndex(idx)
        dialog._format_buttons[ExportFormat.CSV].setChecked(True)
        emitted = []
        dialog.export_completed.connect(lambda r: emitted.append(r))
        dialog._on_export()
        assert len(emitted) == 1
        result = emitted[0]
        assert isinstance(result, ExportResult)
        assert result.success, f"Export failed: {result.error}"
        dialog.close()

    def export_filtered_results():
        tmp = _make_tmp_dir()
        dialog = _fresh_dialog(tmp)
        idx = dialog._source_combo.findData(ExportSource.FILTERED_RESULTS)
        dialog._source_combo.setCurrentIndex(idx)
        dialog._format_buttons[ExportFormat.TXT].setChecked(True)
        emitted = []
        dialog.export_completed.connect(lambda r: emitted.append(r))
        dialog._on_export()
        assert len(emitted) == 1
        result = emitted[0]
        assert isinstance(result, ExportResult), f"Expected ExportResult, got {type(result)}"
        assert result.success, f"Export failed: {result.error}"
        dialog.close()

    def export_multi_format():
        tmp = _make_tmp_dir()
        dialog = _fresh_dialog(tmp)
        idx = dialog._source_combo.findData(ExportSource.ENTIRE_SCAN)
        dialog._source_combo.setCurrentIndex(idx)
        dialog._format_buttons[ExportFormat.CSV].setChecked(True)
        dialog._format_buttons[ExportFormat.JSON].setChecked(True)
        dialog._format_buttons[ExportFormat.TXT].setChecked(True)
        emitted = []
        dialog.export_completed.connect(lambda r: emitted.append(r))
        dialog._on_export()
        assert len(emitted) == 1
        results_list = emitted[0]
        assert isinstance(results_list, list), f"Expected list, got {type(results_list)}"
        assert len(results_list) == 3
        for r in results_list:
            assert r.success, f"Export {r.request.format} failed: {r.error}"
        dialog.close()

    test("Entire Scan export", export_entire_scan)
    test("Selected Files export", export_selected_files)
    test("Duplicate Analysis export", export_duplicate_analysis)
    test("Selected Duplicate Group export", export_selected_duplicate_group)
    test("Filtered Results export", export_filtered_results)
    test("Multi-format export", export_multi_format)


# =============================================================================
# Workflow 8: Previous Scan export
# =============================================================================

def test_previous_scan_export():
    print("\n=== Workflow: Previous Scan Export ===")

    session, results = _make_session_with_results()

    def switch_to_cached_and_export():
        tmp = _make_tmp_dir()
        cache = _fresh_cache()

        s2 = ScanSession(folder="C:/previous_scan", algorithms=["MD5"])
        s2.add_result(_make_result("old_file.txt", "xyz789", 500, algo="MD5"), 500)
        s2.summary = ScanSummary(1, 1, 1, 0, 0, 0.3)
        cache.add_session(s2)

        dialog = ExportDialog(
            session,
            default_export_folder=str(tmp),
            session_cache_service=cache,
        )
        # Reset format buttons
        for btn in dialog._format_buttons.values():
            btn.setChecked(False)

        # Switch to cached session
        dialog._scan_combo.setCurrentIndex(1)
        assert dialog._session.session_id == s2.session_id, f"Session not switched: {dialog._session.folder}"

        # Export
        dialog._format_buttons[ExportFormat.CSV].setChecked(True)
        emitted = []
        dialog.export_completed.connect(lambda r: emitted.append(r))
        dialog._on_export()
        assert len(emitted) == 1
        result = emitted[0]
        assert isinstance(result, ExportResult)
        assert result.success, f"Previous scan export failed: {result.error}"
        dialog.close()

    test("Switch to cached session and export", switch_to_cached_and_export)


# =============================================================================
# Workflow 9: Export Preview updates
# =============================================================================

def test_export_preview():
    print("\n=== Workflow: Export Preview Updates ===")

    session, results = _make_session_with_results()
    tmp = _make_tmp_dir()

    def preview_updates_on_source_change():
        dialog = ExportDialog(session, default_export_folder=str(tmp))
        # Reset and set only CSV
        for btn in dialog._format_buttons.values():
            btn.setChecked(False)
        dialog._format_buttons[ExportFormat.CSV].setChecked(True)

        idx = dialog._source_combo.findData(ExportSource.ENTIRE_SCAN)
        dialog._source_combo.setCurrentIndex(idx)
        dialog._on_source_changed()
        summary = dialog._summary_labels["files"].text()
        assert summary == "5", f"Expected '5' in '{summary}'"

        idx = dialog._source_combo.findData(ExportSource.DUPLICATE_ANALYSIS)
        dialog._source_combo.setCurrentIndex(idx)
        dialog._on_source_changed()
        dialog.close()

    def preview_file_count_matches_selection():
        dialog = ExportDialog(
            session,
            default_export_folder=str(tmp),
            selected_results=[results[0]],
        )
        for btn in dialog._format_buttons.values():
            btn.setChecked(False)
        dialog._format_buttons[ExportFormat.CSV].setChecked(True)
        idx = dialog._source_combo.findData(ExportSource.SELECTED_FILES)
        dialog._source_combo.setCurrentIndex(idx)
        dialog._on_source_changed()
        summary = dialog._summary_labels["files"].text()
        assert summary == "1", f"Expected '1' in '{summary}'"
        dialog.close()

    test("Preview updates on source change", preview_updates_on_source_change)
    test("Preview file count matches selection", preview_file_count_matches_selection)


# =============================================================================
# Workflow 10: DataTable (Scan Results)
# =============================================================================

def test_data_table():
    print("\n=== Workflow: DataTable / Scan Results ===")

    session, results = _make_session_with_results()

    def table_loads_results():
        table = DataTable()
        table.set_results(results, ["SHA256"])
        assert table.row_count() == 5

    def table_selected_results():
        table = DataTable()
        table.set_results(results, ["SHA256"])
        sel = table.selected_results()
        assert isinstance(sel, list)

    def table_filtered_results():
        table = DataTable()
        table.set_results(results, ["SHA256"])
        filt = table.filtered_results()
        assert len(filt) == 5

    def table_filter_by_text():
        table = DataTable()
        table.set_results(results, ["SHA256"])
        table._search.setText("file1")
        filt = table.filtered_results()
        assert len(filt) == 1, f"Expected 1 filtered, got {len(filt)}"

    def table_clear():
        table = DataTable()
        table.set_results(results, ["SHA256"])
        table.clear()
        assert table.row_count() == 0

    test("Table loads results", table_loads_results)
    test("Table selected_results returns list", table_selected_results)
    test("Table filtered_results returns all", table_filtered_results)
    test("Table filter by text", table_filter_by_text)
    test("Table clear", table_clear)


# =============================================================================
# Workflow 11: Session Cache
# =============================================================================

def test_session_cache():
    print("\n=== Workflow: Session Cache ===")

    def basic_operations():
        cache = _fresh_cache()
        s1 = ScanSession(folder="C:/scan1", algorithms=["SHA256"])
        s2 = ScanSession(folder="C:/scan2", algorithms=["MD5"])
        cache.add_session(s1)
        cache.add_session(s2)
        sessions = cache.list_sessions()
        assert len(sessions) == 2, f"Expected 2 sessions, got {len(sessions)}"

    def cache_clear():
        cache = _fresh_cache()
        s1 = ScanSession(folder="C:/scan1", algorithms=["SHA256"])
        cache.add_session(s1)
        cache.clear()
        assert len(cache.list_sessions()) == 0

    test("Basic cache operations", basic_operations)
    test("Cache clear", cache_clear)


# =============================================================================
# Workflow 12: Summary Card
# =============================================================================

def test_summary_card():
    print("\n=== Workflow: Summary Card ===")

    session, results = _make_session_with_results()
    tmp = _make_tmp_dir()

    def summary_updates():
        dialog = ExportDialog(session, default_export_folder=str(tmp))
        for btn in dialog._format_buttons.values():
            btn.setChecked(False)
        dialog._format_buttons[ExportFormat.CSV].setChecked(True)
        # Trigger a full update cycle
        dialog._on_source_changed()
        dialog._update_summary_card()
        files_text = dialog._summary_labels["files"].text()
        assert files_text != "-", f"Files label not updated: '{files_text}'"
        algo_text = dialog._summary_labels["algorithms"].text()
        assert "SHA256" in algo_text, f"Expected 'SHA256' in '{algo_text}'"
        dialog.close()

    def summary_shows_duplicates():
        dialog = ExportDialog(session, default_export_folder=str(tmp))
        # Force a full source change + summary update cycle
        dialog._on_source_changed()
        dialog._update_summary_card()
        dup_visible = not dialog._summary_wrappers["duplicates"].isHidden()
        assert dup_visible, "Duplicates should be visible when duplicates exist"
        dialog.close()

    test("Summary card updates correctly", summary_updates)
    test("Summary shows duplicates when present", summary_shows_duplicates)


# =============================================================================
# Main
# =============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("Pramaan -- Runtime Verification")
    print("=" * 60)

    test_export_session()
    test_export_dialog_construction()
    test_source_combo_population()
    test_selected_files_panel()
    test_duplicate_group_panel()
    test_filter_panel()
    test_export_execution()
    test_previous_scan_export()
    test_export_preview()
    test_data_table()
    test_session_cache()
    test_summary_card()

    print("\n" + "=" * 60)
    print(f"RESULTS: {PASS} passed, {FAIL} failed")
    print("=" * 60)

    if ISSUES:
        print("\n=== FAILURES ===")
        for name, error, tb in ISSUES:
            print(f"\n--- {name} ---")
            print(tb)

    sys.exit(1 if FAIL > 0 else 0)
