"""Unit tests for duplicate detection models."""

from __future__ import annotations

import os

import pytest

from app.models.duplicates import DuplicateAnalysis, DuplicateGroup
from folderhash.models import FileRecord, FileStatus, HashResult
from pathlib import Path


@pytest.fixture(scope="module")
def qapp():
    """Ensure an offscreen QApplication is running for widget tests."""
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance()
    if app is None:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        app = QApplication([])
    return app


def _make_group(digest: str = "abc", count: int = 2, size: int = 100) -> DuplicateGroup:
    records = [
        FileRecord(path=Path(f"C:/dup{i}.txt"), relative_path=Path(f"dup{i}.txt"), size=size)
        for i in range(count)
    ]
    results = [
        HashResult(record=rec, status=FileStatus.HASHED, digests={"SHA256": digest})
        for rec in records
    ]
    return DuplicateGroup(digest=digest, algorithm="SHA256", files=results)


class TestDuplicateGroup:
    def test_empty_group(self):
        group = DuplicateGroup(digest="abc123", algorithm="SHA256")
        assert group.file_count == 0
        assert group.total_size == 0
        assert group.wasted_space == 0

    def test_single_file_no_waste(self):
        record = FileRecord(
            path=Path("C:/test.txt"), relative_path=Path("test.txt"), size=100
        )
        result = HashResult(record=record, status=FileStatus.HASHED, digests={"SHA256": "abc"})
        group = DuplicateGroup(digest="abc", algorithm="SHA256", files=[result])
        assert group.file_count == 1
        assert group.total_size == 100
        assert group.wasted_space == 0

    def test_duplicate_files_calculate_waste(self):
        records = [
            FileRecord(path=Path(f"C:/file{i}.txt"), relative_path=Path(f"file{i}.txt"), size=100)
            for i in range(3)
        ]
        results = [
            HashResult(record=rec, status=FileStatus.HASHED, digests={"SHA256": "abc"})
            for rec in records
        ]
        group = DuplicateGroup(digest="abc", algorithm="SHA256", files=results)
        assert group.file_count == 3
        assert group.total_size == 300
        assert group.wasted_space == 200  # 300 - 100


class TestDuplicateAnalysis:
    def test_empty_analysis(self):
        analysis = DuplicateAnalysis()
        assert analysis.is_empty()
        assert analysis.duplicate_group_count == 0
        assert analysis.duplicate_file_count == 0
        assert analysis.total_wasted_space == 0

    def test_analysis_with_groups(self):
        group1 = DuplicateGroup(
            digest="aaa", algorithm="SHA256",
            files=[
                HashResult(
                    record=FileRecord(Path("f1"), Path("f1"), 50),
                    status=FileStatus.HASHED, digests={"SHA256": "aaa"}
                ),
                HashResult(
                    record=FileRecord(Path("f2"), Path("f2"), 50),
                    status=FileStatus.HASHED, digests={"SHA256": "aaa"}
                ),
            ]
        )
        group2 = DuplicateGroup(
            digest="bbb", algorithm="SHA256",
            files=[
                HashResult(
                    record=FileRecord(Path("f3"), Path("f3"), 200),
                    status=FileStatus.HASHED, digests={"SHA256": "bbb"}
                ),
                HashResult(
                    record=FileRecord(Path("f4"), Path("f4"), 200),
                    status=FileStatus.HASHED, digests={"SHA256": "bbb"}
                ),
            ]
        )
        analysis = DuplicateAnalysis(duplicate_groups=[group1, group2])
        assert not analysis.is_empty()
        assert analysis.duplicate_group_count == 2
        assert analysis.duplicate_file_count == 4
        assert analysis.total_wasted_space == 50 + 200  # waste from both groups


class TestDuplicateFilesModel:
    """UI-003: result_at accessor on the files model."""

    def test_result_at_returns_row(self, qapp):
        from app.ui.components.duplicates_table import DuplicateFilesModel

        group = _make_group(count=3)
        model = DuplicateFilesModel()
        model.set_group(group)
        assert model.result_at(0) is group.files[0]
        assert model.result_at(2) is group.files[2]

    def test_result_at_out_of_range(self, qapp):
        from app.ui.components.duplicates_table import DuplicateFilesModel

        model = DuplicateFilesModel()
        assert model.result_at(0) is None
        model.set_group(_make_group(count=2))
        assert model.result_at(-1) is None
        assert model.result_at(2) is None


class TestDuplicateGroupsModelTerminology:
    """UI-004: neutral terminology and styling for redundant bytes."""

    def test_wasted_header_is_redundant_bytes(self, qapp):
        from PySide6.QtCore import Qt
        from app.ui.components.duplicates_table import COL_WASTED, DuplicateGroupsModel

        model = DuplicateGroupsModel()
        header = model.headerData(
            COL_WASTED, Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole
        )
        assert header == "Redundant Bytes"

    def test_wasted_column_has_no_foreground_role(self, qapp):
        from PySide6.QtCore import Qt
        from app.ui.components.duplicates_table import COL_WASTED, DuplicateGroupsModel

        model = DuplicateGroupsModel()
        model.set_groups([_make_group()])
        index = model.index(0, COL_WASTED)
        assert model.data(index, Qt.ItemDataRole.ForegroundRole) is None


class TestDuplicatesViewActions:
    """UI-003/005: context actions and empty-state navigation."""

    def test_scan_requested_signal_on_button_click(self, qapp):
        from app.ui.views.duplicates_view import DuplicatesView

        view = DuplicatesView()
        received = []
        view.scan_requested.connect(lambda: received.append(True))
        view._scan_button.click()
        assert received == [True]

    def test_copy_path_action(self, qapp):
        from PySide6.QtGui import QGuiApplication
        from app.ui.views.duplicates_view import DuplicatesView

        view = DuplicatesView()
        toasts = []
        view.toast_requested.connect(toasts.append)
        view._copy_text("C:/dup0.txt", "Path copied")
        assert QGuiApplication.clipboard().text() == "C:/dup0.txt"
        assert toasts == ["Path copied"]

    def test_context_menu_result_resolution(self, qapp):
        from app.ui.views.duplicates_view import DuplicatesView

        view = DuplicatesView()
        group = _make_group(count=2)
        view._files_model.set_group(group)
        index = view._files_model.index(1, 0)
        assert view._result_at(index) is group.files[1]

    def test_reveal_missing_file_shows_toast(self, qapp):
        from app.ui.views.duplicates_view import DuplicatesView

        view = DuplicatesView()
        toasts = []
        view.toast_requested.connect(toasts.append)
        view._reveal_file(Path("C:/definitely/not/here/nope.txt"))
        assert toasts == ["File not found on disk"]
