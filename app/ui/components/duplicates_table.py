"""Table models for duplicate groups and files.

Provides QAbstractTableModel implementations for displaying duplicates:
- DuplicateGroupsModel: Groups of duplicate files (hash digest, file count, size, waste)
- DuplicateFilesModel: Files in a selected duplicate group (path, size, status)

Uses Qt roles for styling (ForegroundRole, BackgroundRole) instead of setProperty().
All formatting is centralized in app.utils.formatters for consistency.
"""

from __future__ import annotations

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt

from app.models.duplicates import DuplicateAnalysis, DuplicateGroup
from app.utils.formatters import (
    format_hash,
    format_size,
    format_status_color,
    format_status_label,
)

#: Column indices for groups table.
COL_DIGEST = 0
COL_FILES = 1
COL_SIZE = 2
COL_WASTED = 3
_GROUP_HEADERS = ("Digest", "Files", "Total Size", "Redundant Bytes")

#: Column indices for files table.
COL_PATH = 0
COL_FILE_SIZE = 1
COL_STATUS = 2
_FILE_HEADERS = ("Path", "Size", "Status")


class DuplicateGroupsModel(QAbstractTableModel):
    """Model for duplicate groups table.
    
    Displays groups sorted by wasted space (descending), with columns:
    - Digest (truncated, full shown in tooltip)
    - File count (centered)
    - Total size (right-aligned)
    - Redundant bytes (right-aligned, neutral styling)
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._groups: list[DuplicateGroup] = []

    def set_groups(self, groups: list[DuplicateGroup]) -> None:
        """Replace all rows with a new group list."""
        self.beginResetModel()
        self._groups = list(groups)
        self.endResetModel()

    def group_at(self, row: int) -> DuplicateGroup | None:
        """Return the DuplicateGroup at the given row, or None."""
        if 0 <= row < len(self._groups):
            return self._groups[row]
        return None

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self._groups)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return len(_GROUP_HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):  # noqa: N802
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if orientation == Qt.Orientation.Horizontal:
            return _GROUP_HEADERS[section]
        return section + 1

    def data(self, index: QModelIndex, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None

        group = self._groups[index.row()]
        column = index.column()

        if role == Qt.ItemDataRole.DisplayRole:
            if column == COL_DIGEST:
                return format_hash(group.digest)
            if column == COL_FILES:
                return str(group.file_count)
            if column == COL_SIZE:
                return format_size(group.total_size)
            if column == COL_WASTED:
                return format_size(group.wasted_space)

        if role == Qt.ItemDataRole.ToolTipRole:
            if column == COL_DIGEST:
                return group.digest

        if role == Qt.ItemDataRole.TextAlignmentRole:
            if column in (COL_FILES, COL_SIZE, COL_WASTED):
                return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        # UI-004: redundant bytes are a neutral metric, not a warning. No
        # ForegroundRole styling for COL_WASTED.

        return None


class DuplicateFilesModel(QAbstractTableModel):
    """Model for files in a selected duplicate group.
    
    Displays files with columns:
    - Path (relative if available, with absolute shown in tooltip)
    - Size (right-aligned)
    - Status (colored green for HASHED, gray for other statuses)
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._group: DuplicateGroup | None = None

    def set_group(self, group: DuplicateGroup | None) -> None:
        """Load a new duplicate group."""
        self.beginResetModel()
        self._group = group
        self.endResetModel()

    def result_at(self, row: int):
        """Return the HashResult at the given row, or None."""
        if self._group is not None and 0 <= row < len(self._group.files):
            return self._group.files[row]
        return None

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() or self._group is None else len(self._group.files)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return len(_FILE_HEADERS)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):  # noqa: N802
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if orientation == Qt.Orientation.Horizontal:
            return _FILE_HEADERS[section]
        return section + 1

    def data(self, index: QModelIndex, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or self._group is None:
            return None

        result = self._group.files[index.row()]
        column = index.column()

        if role == Qt.ItemDataRole.DisplayRole:
            if column == COL_PATH:
                path = result.record.relative_path or result.record.path
                return str(path)
            if column == COL_FILE_SIZE:
                return format_size(result.record.size or 0)
            if column == COL_STATUS:
                return format_status_label(result.status)

        if role == Qt.ItemDataRole.ToolTipRole:
            if column == COL_PATH:
                return str(result.record.path)

        if role == Qt.ItemDataRole.TextAlignmentRole:
            if column in (COL_FILE_SIZE, COL_STATUS):
                return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        if role == Qt.ItemDataRole.ForegroundRole:
            if column == COL_STATUS:
                return format_status_color(result.status)

        return None
