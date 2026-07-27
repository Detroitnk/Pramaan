"""Duplicates view -- professional duplicate detection UI.

Displays duplicate files grouped by hash digest from the last scan. Shows:
- Duplicate group summary (hash, file count, sizes, wasted space)
- File details for each group (path, size, modified date)
- Search, sort, and filter options
- Context menu actions (Open, Reveal, Copy Path)

v1.1.0: Core duplicate detection feature integrated into every scan.

Architecture: Uses QTableView + QAbstractTableModel (per AD-005) for scalability
and proper Qt styling via roles (ForegroundRole, BackgroundRole).
"""

from __future__ import annotations

import logging
import subprocess
from pathlib import Path

from PySide6.QtCore import QModelIndex, QPoint, Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QFrame,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QSplitter,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from app.models.duplicates import DuplicateAnalysis, DuplicateGroup
from app.models.scan_session import ScanSession
from app.ui.components.duplicates_table import DuplicateFilesModel, DuplicateGroupsModel
from app.ui.icons import make_icon, make_pixmap
from app.utils.formatters import format_size

logger = logging.getLogger(__name__)


class DuplicatesView(QFrame):
    """Professional duplicate detection results view.
    
    Uses QTableView + QAbstractTableModel for both groups and files tables,
    following AD-005 for scalability and proper Qt styling via roles.
    """

    #: Request to show a toast notification.
    toast_requested = Signal(str)

    #: Request navigation to the Scan view (UI-005 empty-state action).
    scan_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setProperty("role", "card")
        
        self._analysis: DuplicateAnalysis | None = None
        self._current_group: DuplicateGroup | None = None
        self._filtered_groups: list[DuplicateGroup] = []

        # Create models.
        self._groups_model = DuplicateGroupsModel()
        self._files_model = DuplicateFilesModel()

        from app.ui.themes.theme_manager import current_theme
        t = current_theme()
        root = QVBoxLayout(self)
        root.setContentsMargins(t.spacing.content_margin, t.spacing.content_margin, t.spacing.content_margin, t.spacing.content_margin)
        root.setSpacing(t.spacing.field_gap)

        # Header with search.
        header = QVBoxLayout()
        header.setSpacing(t.spacing.sm)

        title_row = QVBoxLayout()
        title = QLabel("Duplicate Files")
        title.setProperty("role", "h2")
        title_row.addWidget(title)
        header.addLayout(title_row)

        # Summary stats (shown when duplicates exist).
        self._stats_label = QLabel()
        self._stats_label.setProperty("role", "secondary")
        header.addWidget(self._stats_label)

        # Search bar.
        self._search = QLineEdit()
        self._search.setPlaceholderText("Search files by path...")
        self._search.textChanged.connect(self._on_search)
        header.addWidget(self._search)

        root.addLayout(header)

        # Main content: splitter with groups on left, files on right.
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(4)

        # Left panel: duplicate groups.
        left_panel = QFrame()
        left_panel.setProperty("role", "panel")
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(t.spacing.sm)

        groups_label = QLabel("Duplicate Groups")
        groups_label.setProperty("role", "h3")
        left_layout.addWidget(groups_label)

        self._groups_table = QTableView()
        self._groups_table.setModel(self._groups_model)
        # UI-006: digest sizes to contents; the Files column absorbs slack so a
        # truncated hash does not dominate the panel.
        self._groups_table.horizontalHeader().setStretchLastSection(False)
        self._groups_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self._groups_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self._groups_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self._groups_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self._groups_table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self._groups_table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self._groups_table.selectionModel().selectionChanged.connect(self._on_group_selected)
        left_layout.addWidget(self._groups_table)

        splitter.addWidget(left_panel)
        splitter.setCollapsible(0, False)

        # Right panel: files in selected group.
        right_panel = QFrame()
        right_panel.setProperty("role", "panel")
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(t.spacing.sm)

        files_label = QLabel("Files in Group")
        files_label.setProperty("role", "h3")
        right_layout.addWidget(files_label)

        self._files_table = QTableView()
        self._files_table.setModel(self._files_model)
        self._files_table.horizontalHeader().setStretchLastSection(False)
        self._files_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self._files_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self._files_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self._files_table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self._files_table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        # UI-003: context actions for investigators (copy path/hash, reveal).
        self._files_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._files_table.customContextMenuRequested.connect(self._on_file_context_menu)
        self._files_table.doubleClicked.connect(self._on_file_double_clicked)
        right_layout.addWidget(self._files_table)

        splitter.addWidget(right_panel)
        splitter.setCollapsible(1, False)

        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 3)
        root.addWidget(splitter, 1)

        # Empty state (shown when no scan or no duplicates).
        self._empty_container = QWidget()
        empty_layout = QVBoxLayout(self._empty_container)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.setSpacing(t.spacing.section_gap)
        
        empty_icon = QLabel()
        empty_icon.setPixmap(make_pixmap("copy", tone="muted", size=t.sizing.icon_xxl))
        empty_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(empty_icon)
        
        self._empty_label = QLabel(
            "No duplicate files found in the last scan.\nRun a scan to analyze your files."
        )
        self._empty_label.setProperty("role", "secondary")
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(self._empty_label)

        # UI-005: escape hatch from the empty state.
        self._scan_button = QPushButton("Go to Scanner")
        self._scan_button.setProperty("variant", "primary")
        self._scan_button.clicked.connect(self.scan_requested.emit)
        empty_layout.addWidget(self._scan_button, 0, Qt.AlignmentFlag.AlignHCenter)
        
        root.addWidget(self._empty_container)
        root.setStretchFactor(self._empty_container, 1)

        self._update_ui()

    def set_scan_session(self, session: ScanSession) -> None:
        """Load and display duplicate analysis from a scan session."""
        self._analysis = session.duplicate_analysis
        self._current_group = None
        self._filtered_groups = []
        self._update_ui()

    def selected_group(self) -> DuplicateGroup | None:
        """Return the currently selected duplicate group, or None.

        Used by the Export Center to export the selected group (v1.1.0 M4.1).
        """
        return self._current_group

    def _update_ui(self) -> None:
        """Refresh the UI from the current analysis."""
        has_analysis = self._analysis is not None and not self._analysis.is_empty()

        if has_analysis:
            self._empty_container.hide()
            self._groups_table.show()
            self._files_table.show()
            self._stats_label.show()
            self._search.show()

            # Update stats.
            stats = (
                f"{self._analysis.duplicate_group_count} groups · "
                f"{self._analysis.duplicate_file_count} files · "
                f"{format_size(self._analysis.total_wasted_space)} redundant"
            )
            self._stats_label.setText(stats)

            # Populate groups table (filtered by search).
            self._refresh_groups_table()
        else:
            self._empty_container.show()
            self._groups_table.hide()
            self._files_table.hide()
            self._stats_label.hide()
            self._search.hide()
            self._groups_model.set_groups([])
            self._files_model.set_group(None)

    def _refresh_groups_table(self) -> None:
        """Repopulate the groups table (respecting search filter)."""
        if self._analysis is None:
            self._groups_model.set_groups([])
            return

        self._filtered_groups = self._filter_groups(
            self._analysis.duplicate_groups, self._search.text()
        )

        self._groups_model.set_groups(self._filtered_groups)

        if self._filtered_groups and not self._current_group:
            self._groups_table.selectRow(0)
            self._on_group_selected()

    def _on_group_selected(self) -> None:
        """Handle group selection change."""
        selected = self._groups_table.selectionModel().selectedIndexes()
        if not selected:
            self._current_group = None
            self._files_model.set_group(None)
            return

        row = selected[0].row()
        if 0 <= row < len(self._filtered_groups):
            self._current_group = self._filtered_groups[row]
            self._files_model.set_group(self._current_group)

    def _on_search(self, text: str) -> None:
        """Handle search text change."""
        self._refresh_groups_table()

    def _result_at(self, index: QModelIndex):
        """Return the HashResult for a files-table index, or None."""
        if not index.isValid():
            return None
        return self._files_model.result_at(index.row())

    def _on_file_context_menu(self, pos: QPoint) -> None:
        """Show context actions for the file under the cursor (UI-003)."""
        result = self._result_at(self._files_table.indexAt(pos))
        if result is None:
            return

        menu = QMenu(self._files_table)

        copy_path = menu.addAction("Copy Path")
        copy_path.triggered.connect(
            lambda: self._copy_text(str(result.record.path), "Path copied")
        )

        if self._current_group is not None:
            copy_hash = menu.addAction("Copy Hash")
            copy_hash.triggered.connect(
                lambda: self._copy_text(self._current_group.digest, "Hash copied")
            )

        open_location = menu.addAction("Open File Location")
        open_location.triggered.connect(lambda: self._reveal_file(result.record.path))

        menu.exec(self._files_table.viewport().mapToGlobal(pos))

    def _on_file_double_clicked(self, index: QModelIndex) -> None:
        """Open the file location on double-click (UI-003)."""
        result = self._result_at(index)
        if result is not None:
            self._reveal_file(result.record.path)

    def _copy_text(self, text: str, message: str) -> None:
        """Copy text to the clipboard and show feedback."""
        QGuiApplication.clipboard().setText(text)
        self.toast_requested.emit(message)

    def _reveal_file(self, path: Path) -> None:
        """Reveal (select) the file in Windows Explorer."""
        if not path.exists():
            self.toast_requested.emit("File not found on disk")
            return
        subprocess.Popen(  # noqa: S603, S607
            ["explorer", "/select,", str(path)],
            creationflags=subprocess.CREATE_NO_WINDOW,
        )

    @staticmethod
    def _filter_groups(
        groups: list[DuplicateGroup], query: str
    ) -> list[DuplicateGroup]:
        """Filter duplicate groups by search query (searches file paths)."""
        if not query.strip():
            return groups

        query_lower = query.lower()
        filtered = []

        for group in groups:
            # Check if any file in the group matches the query.
            for result in group.files:
                path = str(result.record.path).lower()
                if query_lower in path:
                    filtered.append(group)
                    break  # Group is already in filtered, skip other files.

        return filtered

