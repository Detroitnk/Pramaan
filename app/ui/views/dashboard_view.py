"""Dashboard view -- the home screen.

A professional overview with hero stat cards, Quick Actions, System Information,
Selected Algorithm, Recent Activity, and Folder Statistics. Per the project
brief, only real values are shown -- there is no fabricated data. Statistics stay
empty until an actual scan completes, at which point the main window updates
them via :meth:`update_last_scan`.
"""

from __future__ import annotations

import platform

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QFont, QFontMetrics
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
)

from app.constants import DESKTOP_VERSION, ENGINE_VERSION
from app.models.scan_session import ScanSession
from app.services.history_service import HistoryService
from app.services.export_history_service import ExportHistoryService
from app.ui.components.pagination import PaginationPanel
from app.ui.components.stat_card import StatCard
from app.ui.icons import make_icon, make_pixmap
from app.utils.formatters import format_duration




class _Card(QFrame):
    """A titled content card with consistent styling."""

    def __init__(self, title: str, icon_name: str | None = None, parent=None) -> None:
        super().__init__(parent)
        self.setProperty("role", "card")
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(24, 20, 24, 20)
        self._layout.setSpacing(16)

        header = QHBoxLayout()
        header.setSpacing(12)
        if icon_name:
            icon = QLabel()
            icon.setPixmap(make_pixmap(icon_name, tone="muted", size=16))
            header.addWidget(icon)
        heading = QLabel(title)
        heading.setProperty("role", "h3")
        header.addWidget(heading)
        header.addStretch(1)
        self._layout.addLayout(header)

    def add(self, widget: QWidget) -> None:
        self._layout.addWidget(widget)

    def add_kv(self, key: str, value: str) -> QLabel:
        row = QHBoxLayout()
        row.setSpacing(12)
        k = QLabel(key)
        k.setProperty("role", "muted")
        v = QLabel(value)
        v.setAlignment(Qt.AlignmentFlag.AlignRight)
        row.addWidget(k)
        row.addStretch(1)
        row.addWidget(v)
        container = QWidget()
        container.setLayout(row)
        self._layout.addWidget(container)
        return v


class DashboardView(QWidget):
    """Home screen with quick actions and real system/scan information."""

    #: Emitted when the user clicks the "New Scan" quick action.
    new_scan_requested = Signal()

    # Empty State Constants
    EMPTY_FILES = "No scans yet"
    EMPTY_ERRORS = "No errors"
    EMPTY_SCAN_TIME = "Not Available"

    def __init__(
        self,
        supported_algorithms: list[str],
        history_service: HistoryService | None = None,
        export_history_service: ExportHistoryService | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._history = history_service
        self._export_history = export_history_service

        if self._history:
            self._history.add_listener(self._on_history_changed)
        if self._export_history:
            self._export_history.add_listener(self._on_export_history_changed)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        scroll.setWidget(content)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(scroll)

        outer = QVBoxLayout(content)
        outer.setContentsMargins(28, 28, 28, 28)
        outer.setSpacing(20)

        # -- Page header --
        header_widget = QWidget()
        header_layout = QHBoxLayout(header_widget)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(16)

        title_col = QVBoxLayout()
        title_col.setSpacing(4)
        title = QLabel("Dashboard")
        title.setProperty("role", "h1")
        title_col.addWidget(title)

        subtitle = QLabel("Professional file integrity for digital forensics")
        subtitle.setProperty("role", "secondary")
        title_col.addWidget(subtitle)
        header_layout.addLayout(title_col, 1)

        new_scan_btn = QPushButton("  New Scan")
        new_scan_btn.setProperty("variant", "primary")
        new_scan_btn.setIcon(make_icon("folder-scan", tone="on_accent"))
        new_scan_btn.setIconSize(QSize(16, 16))
        new_scan_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        new_scan_btn.clicked.connect(self.new_scan_requested.emit)
        header_layout.addWidget(new_scan_btn, 0, Qt.AlignmentFlag.AlignTop)
        outer.addWidget(header_widget)

        # -- Hero stat cards row --
        stats_row = QHBoxLayout()
        stats_row.setSpacing(16)
        self._hero_files = StatCard("Files Hashed", self.EMPTY_FILES, "database")
        self._hero_errors = StatCard("Errors", self.EMPTY_ERRORS, "alert-triangle")
        self._hero_elapsed = StatCard("Last Scan Time", self.EMPTY_SCAN_TIME, "clock")
        
        algo_count = str(len(supported_algorithms))
        self._hero_algo = StatCard("Available Hash Algorithms", algo_count, "hash")
        self._hero_algo.setToolTip("\n".join(supported_algorithms))
        
        stats_row.addWidget(self._hero_files)
        stats_row.addWidget(self._hero_errors)
        stats_row.addWidget(self._hero_elapsed)
        stats_row.addWidget(self._hero_algo)
        outer.addLayout(stats_row)

        # -- Two-column cards --
        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(16)

        grid.addWidget(self._quick_actions_card(), 0, 0, 1, 2)
        grid.addWidget(self._recent_scans_card(), 1, 0, 1, 2)
        grid.addWidget(self._recent_exports_card(), 2, 0, 1, 2)
        outer.addLayout(grid)

        outer.addStretch(1)

    def _quick_actions_card(self) -> _Card:
        card = _Card("Quick Actions", "activity")
        new_scan = QPushButton("  Start New Scan")
        new_scan.setProperty("variant", "primary")
        new_scan.setIcon(make_icon("folder-scan", tone="on_accent"))
        new_scan.setIconSize(QSize(16, 16))
        new_scan.setCursor(Qt.CursorShape.PointingHandCursor)
        new_scan.clicked.connect(self.new_scan_requested.emit)
        card.add(new_scan)
        hint = QLabel("Select a folder to generate cryptographic hashes and create a verifiable integrity report.")
        hint.setProperty("role", "muted")
        hint.setWordWrap(True)
        card.add(hint)
        return card

    def _create_table(self, headers: list[str]) -> QTableWidget:
        table = QTableWidget()
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.horizontalHeader().setStretchLastSection(False)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.verticalHeader().setVisible(False)
        table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setShowGrid(False)
        table.setAlternatingRowColors(True)
        table.setMinimumHeight(150)
        table.setStyleSheet("QTableWidget { border: none; }")
        return table

    def _create_empty_state(self, icon_name: str, text: str) -> QWidget:
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(16)
        
        icon = QLabel()
        icon.setPixmap(make_pixmap(icon_name, tone="muted", size=48))
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon)
        
        label = QLabel(text)
        label.setProperty("role", "secondary")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(label)
        return container

    def _recent_scans_card(self) -> _Card:
        card = _Card("Recent Scans", "folder-scan")
        
        self._scans_table = self._create_table(["Folder", "Timestamp", "Files Hashed", "Duration"])
        card.add(self._scans_table)

        self._scans_empty = self._create_empty_state("folder", "No scans yet")
        card.add(self._scans_empty)
        
        self._scans_pagination = PaginationPanel()
        self._scans_pagination.page_changed.connect(self._load_scans_page)
        card.add(self._scans_pagination)
        
        return card

    def _recent_exports_card(self) -> _Card:
        card = _Card("Recent Exports", "download")
        
        self._exports_table = self._create_table(["Source", "Formats", "File Count", "Size", "Status"])
        card.add(self._exports_table)

        self._exports_empty = self._create_empty_state("file-text", "No exported reports")
        card.add(self._exports_empty)
        
        self._exports_pagination = PaginationPanel()
        self._exports_pagination.page_changed.connect(self._load_exports_page)
        card.add(self._exports_pagination)
        
        return card

    # -- Live updates ---------------------------------------------------------
    def update_selected_algorithm(self, algorithm: str) -> None:
        """Deprecated: Algorithm selection is no longer displayed on the Dashboard."""
        pass

    def update_last_scan(self, session: ScanSession) -> None:
        """Populate statistics from a completed scan (real values only)."""
        summary = session.summary
        if summary is None:
            return
        self._hero_files.set_value(f"{summary.files_hashed:,}")
        self._hero_errors.set_value(f"{summary.errors:,}")
        self._hero_elapsed.set_value(format_duration(summary.elapsed_seconds))
        from pathlib import Path

        folder_name = Path(session.folder).name or session.folder
        # The history_service will trigger a UI update automatically via listeners.

    def _on_history_changed(self) -> None:
        """Triggered when history is added/removed."""
        if not self._history:
            return
        total = self._history.get_total_scans()
        self._scans_pagination.update_state(total)
        # Handle stepping back a page if current page becomes empty and isn't page 1
        if total > 0 and self._scans_pagination.state.current_page > self._scans_pagination.state.total_pages:
            self._scans_pagination.set_page(self._scans_pagination.state.total_pages)
        else:
            self._load_scans_page(self._scans_pagination.state.current_page)

    def _load_scans_page(self, page: int) -> None:
        if not self._history:
            return
        
        total = self._history.get_total_scans()
        if total == 0:
            self._scans_table.setVisible(False)
            self._scans_pagination.setVisible(False)
            self._scans_empty.setVisible(True)
            return

        self._scans_table.setVisible(True)
        self._scans_pagination.setVisible(True)
        self._scans_empty.setVisible(False)

        offset = (page - 1) * self._scans_pagination.state.items_per_page
        entries = self._history.get_scans(offset=offset, limit=self._scans_pagination.state.items_per_page)
        
        self._scans_table.setRowCount(0)
        self._scans_table.setRowCount(len(entries))
        for row, entry in enumerate(entries):
            self._scans_table.setItem(row, 0, QTableWidgetItem(entry.folder_name))
            self._scans_table.setItem(row, 1, QTableWidgetItem(entry.timestamp.split("T")[0]))
            self._scans_table.setItem(row, 2, QTableWidgetItem(f"{entry.files_hashed:,}"))
            self._scans_table.setItem(row, 3, QTableWidgetItem(format_duration(entry.elapsed_seconds)))

    def _on_export_history_changed(self) -> None:
        """Triggered when export history is added/removed."""
        if not self._export_history:
            return
        total = self._export_history.get_total_exports()
        self._exports_pagination.update_state(total)
        if total > 0 and self._exports_pagination.state.current_page > self._exports_pagination.state.total_pages:
            self._exports_pagination.set_page(self._exports_pagination.state.total_pages)
        else:
            self._load_exports_page(self._exports_pagination.state.current_page)

    def _load_exports_page(self, page: int) -> None:
        from app.utils.formatters import format_size
        if not self._export_history:
            return
            
        total = self._export_history.get_total_exports()
        if total == 0:
            self._exports_table.setVisible(False)
            self._exports_pagination.setVisible(False)
            self._exports_empty.setVisible(True)
            return

        self._exports_table.setVisible(True)
        self._exports_pagination.setVisible(True)
        self._exports_empty.setVisible(False)

        offset = (page - 1) * self._exports_pagination.state.items_per_page
        entries = self._export_history.get_exports(offset=offset, limit=self._exports_pagination.state.items_per_page)
        
        self._exports_table.setRowCount(0)
        self._exports_table.setRowCount(len(entries))
        for row, entry in enumerate(entries):
            source = entry.source.value.title() if hasattr(entry.source, "value") else str(entry.source)
            formats = ", ".join(f.value.upper() if hasattr(f, "value") else str(f) for f in entry.formats)
            status = "Success" if entry.success else "Failed"
            self._exports_table.setItem(row, 0, QTableWidgetItem(source))
            self._exports_table.setItem(row, 1, QTableWidgetItem(formats))
            self._exports_table.setItem(row, 2, QTableWidgetItem(f"{entry.file_count:,}"))
            self._exports_table.setItem(row, 3, QTableWidgetItem(format_size(entry.total_size_bytes)))
            self._exports_table.setItem(row, 4, QTableWidgetItem(status))

    def showEvent(self, event) -> None:
        """Initialize lists on first show."""
        super().showEvent(event)
        self._on_history_changed()
        self._on_export_history_changed()
