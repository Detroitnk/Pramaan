"""Verification results table.

Displays verification results in columns:
File Name, Relative Path, Status, Details.

Built on QAbstractTableModel + QTableView for O(1) memory overhead when 
rendering large manifests.
"""

from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import (
    QAbstractTableModel,
    QModelIndex,
    QSortFilterProxyModel,
    Qt,
    Signal,
)
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QTableView,
    QVBoxLayout,
)

from folderhash.verification.verifier import FileVerifyResult, FileVerifyStatus


logger = logging.getLogger(__name__)


from app.ui.themes.theme_manager import current_theme

def _status_color(status: FileVerifyStatus) -> QColor:
    """Return a display color for a FileVerifyStatus."""
    t = current_theme()
    if status == FileVerifyStatus.OK:
        return QColor(t.colors.status_success)
    if status in (FileVerifyStatus.MODIFIED, FileVerifyStatus.HASH_MISMATCH):
        return QColor(t.colors.status_warning)
    if status == FileVerifyStatus.MISSING:
        return QColor(t.colors.status_error)
    if status == FileVerifyStatus.NEW:
        return QColor(t.colors.status_info)
    return QColor(t.colors.text_muted)


class VerificationTableModel(QAbstractTableModel):
    """Table model over a list of FileVerifyResult."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._results: list[FileVerifyResult] = []
        self._headers = ["File Name", "Relative Path", "Status", "Details"]

    def set_results(self, results: list[FileVerifyResult]) -> None:
        self.beginResetModel()
        self._results = list(results)
        self.endResetModel()

    def clear(self) -> None:
        self.beginResetModel()
        self._results = []
        self.endResetModel()
        
    def add_result(self, result: FileVerifyResult) -> None:
        row = len(self._results)
        self.beginInsertRows(QModelIndex(), row, row)
        self._results.append(result)
        self.endInsertRows()

    def result_at(self, row: int) -> FileVerifyResult | None:
        if 0 <= row < len(self._results):
            return self._results[row]
        return None

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self._results)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self._headers)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None

        row = index.row()
        col = index.column()
        result = self._results[row]

        if role == Qt.ItemDataRole.DisplayRole:
            if col == 0:
                return Path(result.path).name
            if col == 1:
                return result.path
            if col == 2:
                return result.status.name
            if col == 3:
                return result.details or ""

        elif role == Qt.ItemDataRole.ForegroundRole:
            if col == 2:
                return _status_color(result.status)

        elif role == Qt.ItemDataRole.TextAlignmentRole:
            return int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        return None

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole):  # noqa: N802
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self._headers[section]
        return None


class VerificationDataTable(QFrame):
    """Wrapper around QTableView and VerificationTableModel with filtering."""

    text_copied = Signal(int)
    details_requested = Signal(int)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        t = current_theme()
        self.setProperty("role", "card")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(t.spacing.md, t.spacing.md, t.spacing.md, t.spacing.md)
        layout.setSpacing(t.spacing.sm)

        # Filter bar
        filter_layout = QHBoxLayout()
        filter_layout.setSpacing(t.spacing.sm)
        self._search_box = QLineEdit()
        self._search_box.setPlaceholderText("Filter results by path or status...")
        self._search_box.textChanged.connect(self._on_search_changed)
        filter_layout.addWidget(self._search_box)
        layout.addLayout(filter_layout)

        # Table
        self._table = QTableView()
        self._table.setFrameShape(QFrame.Shape.NoFrame)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self._table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self._table.setShowGrid(False)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().hide()
        
        self._model = VerificationTableModel(self)
        
        self._proxy = QSortFilterProxyModel(self)
        self._proxy.setSourceModel(self._model)
        self._proxy.setFilterKeyColumn(-1)  # Search all columns
        self._proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        
        self._table.setModel(self._proxy)
        self._table.setSortingEnabled(True)

        header = self._table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Interactive)
        header.resizeSection(0, 200)
        header.resizeSection(2, 100)
        header.resizeSection(3, 300)

        layout.addWidget(self._table, 1)

    def clear(self) -> None:
        """Clear the table."""
        self._model.clear()

    def set_results(self, results: list[FileVerifyResult]) -> None:
        """Populate the table with results."""
        self._model.set_results(results)

    def _on_search_changed(self, text: str) -> None:
        """Update the filter proxy."""
        self._proxy.setFilterFixedString(text)
