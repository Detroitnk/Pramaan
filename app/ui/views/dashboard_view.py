"""Dashboard view -- the home screen.

A refined, minimal overview with hero stat cards, quick-action strip,
recent activity, and export history.  Per the project brief, only real values
are shown -- there is no fabricated data.  Statistics stay empty until an
actual scan completes, at which point the main window updates them via
:meth:`update_last_scan`.
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.models.scan_session import ScanSession
from app.services.history_service import HistoryService
from app.services.export_history_service import ExportHistoryService
from app.ui.components.pagination import PaginationPanel
from app.ui.components.stat_card import StatCard
from app.ui.icons import make_icon, make_pixmap
from app.ui.themes.theme_manager import current_theme
from app.utils.formatters import format_duration


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _apply_card_shadow(widget: QWidget) -> None:
    """Attach a subtle elevation shadow to a card widget."""
    t = current_theme()
    blur, y_off, alpha = t.elevation.sm
    rgb = (0, 0, 0) if t.is_dark else (16, 24, 40)
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur)
    effect.setXOffset(0)
    effect.setYOffset(y_off)
    color = QColor(*rgb)
    color.setAlpha(alpha if not t.is_dark else min(255, alpha * 3))
    effect.setColor(color)
    widget.setGraphicsEffect(effect)


class _SectionCard(QFrame):
    """A titled content card with consistent styling and refined spacing."""

    def __init__(self, title: str, icon_name: str | None = None, parent=None) -> None:
        super().__init__(parent)
        t = current_theme()
        self.setProperty("role", "card")
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(
            t.spacing.card_padding_h,
            t.spacing.card_padding_v,
            t.spacing.card_padding_h,
            t.spacing.card_padding_v,
        )
        self._layout.setSpacing(t.spacing.section_gap)

        # Header row
        header = QHBoxLayout()
        header.setSpacing(t.spacing.sm)
        if icon_name:
            icon = QLabel()
            icon.setPixmap(make_pixmap(icon_name, tone="muted", size=t.sizing.icon_md))
            header.addWidget(icon)
        heading = QLabel(title)
        heading.setProperty("role", "h3")
        header.addWidget(heading)
        header.addStretch(1)
        self._layout.addLayout(header)

    def add(self, widget: QWidget) -> None:
        self._layout.addWidget(widget)


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

class DashboardView(QWidget):
    """Home screen with quick actions and real system/scan information."""

    #: Emitted when the user clicks the "New Scan" quick action.
    new_scan_requested = Signal()

    #: Emitted when the user clicks the "Verify" quick action.
    verify_requested = Signal()

    #: Emitted when the user clicks the "Export" quick action.
    export_requested = Signal()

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

        t = current_theme()

        # -- Scroll wrapper ---------------------------------------------------
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        scroll.setWidget(content)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(scroll)

        outer = QVBoxLayout(content)
        outer.setContentsMargins(
            t.spacing.content_margin,
            t.spacing.content_margin,
            t.spacing.content_margin,
            t.spacing.content_margin,
        )
        outer.setSpacing(t.spacing.xl)  # 24 px between major sections

        # -- Page header ------------------------------------------------------
        header_widget = QWidget()
        header_layout = QHBoxLayout(header_widget)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(t.spacing.section_gap)

        title_col = QVBoxLayout()
        title_col.setSpacing(t.spacing.xs)
        title = QLabel("Dashboard")
        title.setProperty("role", "h1")
        title_col.addWidget(title)

        subtitle = QLabel("Professional file integrity for digital forensics")
        subtitle.setProperty("role", "muted")
        title_col.addWidget(subtitle)
        header_layout.addLayout(title_col, 1)

        new_scan_btn = QPushButton("  New Scan")
        new_scan_btn.setProperty("variant", "primary")
        new_scan_btn.setIcon(make_icon("folder-scan", tone="on_accent"))
        new_scan_btn.setIconSize(QSize(t.sizing.icon_md, t.sizing.icon_md))
        new_scan_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        new_scan_btn.clicked.connect(self.new_scan_requested.emit)
        header_layout.addWidget(new_scan_btn, 0, Qt.AlignmentFlag.AlignTop)
        outer.addWidget(header_widget)

        # -- Hero stat cards --------------------------------------------------
        stats_row = QHBoxLayout()
        stats_row.setSpacing(t.spacing.section_gap)
        self._hero_files = StatCard(
            "Files Hashed", self.EMPTY_FILES, "database", size="hero",
        )
        self._hero_errors = StatCard(
            "Errors", self.EMPTY_ERRORS, "alert-triangle", size="hero",
        )
        self._hero_elapsed = StatCard(
            "Last Scan Time", self.EMPTY_SCAN_TIME, "clock", size="hero",
        )
        algo_count = str(len(supported_algorithms))
        self._hero_algo = StatCard(
            "Hash Algorithms", algo_count, "hash", size="hero",
        )
        self._hero_algo.setToolTip("\n".join(supported_algorithms))

        for card in (self._hero_files, self._hero_errors,
                     self._hero_elapsed, self._hero_algo):
            _apply_card_shadow(card)
            stats_row.addWidget(card)
        outer.addLayout(stats_row)

        # -- Quick actions strip ----------------------------------------------
        outer.addWidget(self._quick_actions_strip(t))

        # -- Recent activity cards --------------------------------------------
        outer.addWidget(self._recent_scans_card())
        outer.addWidget(self._recent_exports_card())

        outer.addStretch(1)

    # -- Quick actions --------------------------------------------------------

    def _quick_actions_strip(self, t) -> QWidget:
        """A horizontal strip of action buttons — refined, no card wrapper."""
        strip = QWidget()
        lay = QHBoxLayout(strip)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(t.spacing.md)

        actions = [
            ("folder-scan", "Start New Scan", "Scan a folder and generate cryptographic hashes",
             self.new_scan_requested),
            ("shield-check", "Verify Integrity", "Verify files against a saved manifest",
             self.verify_requested),
            ("file-down", "Export Report", "Export scan results as DOCX or PDF",
             self.export_requested),
        ]

        action_buttons = []
        for icon_name, label, description, signal in actions:
            btn_card = QFrame()
            btn_card.setProperty("role", "card")
            btn_card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            btn_card.setFixedHeight(80)
            btn_card.setCursor(Qt.CursorShape.PointingHandCursor)

            card_layout = QHBoxLayout(btn_card)
            card_layout.setContentsMargins(
                t.spacing.card_padding_h,
                t.spacing.lg,
                t.spacing.card_padding_h,
                t.spacing.lg,
            )
            card_layout.setSpacing(t.spacing.lg)

            icon_lbl = QLabel()
            icon_lbl.setPixmap(make_pixmap(icon_name, tone="accent", size=t.sizing.icon_xl))
            icon_lbl.setFixedSize(t.sizing.icon_xl, t.sizing.icon_xl)
            card_layout.addWidget(icon_lbl, 0, Qt.AlignmentFlag.AlignVCenter)

            text_col = QVBoxLayout()
            text_col.setSpacing(t.spacing.xs)
            title_lbl = QLabel(label)
            title_lbl.setProperty("role", "bodyStrong")
            text_col.addWidget(title_lbl)
            desc_lbl = QLabel(description)
            desc_lbl.setProperty("role", "muted")
            text_col.addWidget(desc_lbl)
            card_layout.addLayout(text_col, 1)

            arrow = QLabel()
            arrow.setPixmap(make_pixmap("chevron-right", tone="muted", size=t.sizing.icon_md))
            card_layout.addWidget(arrow, 0, Qt.AlignmentFlag.AlignVCenter)

            # Make the entire card clickable via an overlay button
            click_btn = QPushButton(btn_card)
            click_btn.setStyleSheet("background: transparent; border: none;")
            click_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            click_btn.clicked.connect(signal.emit)
            # Size to fill parent on show
            btn_card._click_btn = click_btn  # prevent GC
            action_buttons.append(click_btn)

            lay.addWidget(btn_card)

        for i in range(len(action_buttons) - 1):
            QWidget.setTabOrder(action_buttons[i], action_buttons[i+1])

        return strip

    # -- Tables ---------------------------------------------------------------

    def _create_table(self, headers: list[str]) -> QTableWidget:
        t = current_theme()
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
        # No inline stylesheet — rely on the theme QSS for QTableWidget
        table.setFrameShape(QFrame.Shape.NoFrame)
        return table

    def _create_empty_state(self, icon_name: str, text: str) -> QWidget:
        """A generous, centered empty-state placeholder."""
        t = current_theme()
        container = QWidget()
        container.setMinimumHeight(t.sizing.empty_state_height)
        layout = QVBoxLayout(container)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(t.spacing.md)

        icon = QLabel()
        icon.setPixmap(make_pixmap(icon_name, tone="muted", size=t.sizing.icon_xxl))
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon)

        label = QLabel(text)
        label.setProperty("role", "muted")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(label)
        return container

    # -- Recent scans ---------------------------------------------------------

    def _recent_scans_card(self) -> _SectionCard:
        card = _SectionCard("Recent Scans", "folder-scan")

        self._scans_table = self._create_table(["Folder", "Timestamp", "Files Hashed", "Duration"])
        card.add(self._scans_table)

        self._scans_empty = self._create_empty_state("folder", "No scans yet — start one above")
        card.add(self._scans_empty)

        self._scans_pagination = PaginationPanel()
        self._scans_pagination.page_changed.connect(self._load_scans_page)
        card.add(self._scans_pagination)

        return card

    # -- Recent exports -------------------------------------------------------

    def _recent_exports_card(self) -> _SectionCard:
        card = _SectionCard("Recent Exports", "download")

        self._exports_table = self._create_table(["Source", "Formats", "File Count", "Size", "Status"])
        card.add(self._exports_table)

        self._exports_empty = self._create_empty_state("file-text", "No exported reports yet")
        card.add(self._exports_empty)

        self._exports_pagination = PaginationPanel()
        self._exports_pagination.page_changed.connect(self._load_exports_page)
        card.add(self._exports_pagination)

        return card

    # -- Live updates ---------------------------------------------------------

    def update_last_scan(self, session: ScanSession) -> None:
        """Populate statistics from a completed scan (real values only)."""
        summary = session.summary
        if summary is None:
            return
        self._hero_files.set_value(f"{summary.files_hashed:,}")
        self._hero_errors.set_value(f"{summary.errors:,}")
        self._hero_elapsed.set_value(format_duration(summary.elapsed_seconds))

    def _on_history_changed(self) -> None:
        """Triggered when history is added/removed."""
        if not self._history:
            return
        total = self._history.get_total_scans()
        self._scans_pagination.update_state(total)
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

        self._scans_table.setRowCount(len(entries))
        for row, entry in enumerate(entries):
            cols = [
                entry.folder_name,
                entry.timestamp.split("T")[0],
                f"{entry.files_hashed:,}",
                format_duration(entry.elapsed_seconds)
            ]
            for col, text in enumerate(cols):
                item = self._scans_table.item(row, col)
                if item is None:
                    self._scans_table.setItem(row, col, QTableWidgetItem(text))
                else:
                    item.setText(text)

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

        self._exports_table.setRowCount(len(entries))
        for row, entry in enumerate(entries):
            source = entry.source.value.title() if hasattr(entry.source, "value") else str(entry.source)
            formats = ", ".join(f.value.upper() if hasattr(f, "value") else str(f) for f in entry.formats)
            status = "Success" if entry.success else "Failed"
            cols = [
                source,
                formats,
                f"{entry.file_count:,}",
                format_size(entry.total_size_bytes),
                status
            ]
            for col, text in enumerate(cols):
                item = self._exports_table.item(row, col)
                if item is None:
                    self._exports_table.setItem(row, col, QTableWidgetItem(text))
                else:
                    item.setText(text)

    def showEvent(self, event) -> None:
        """Initialize lists on first show."""
        super().showEvent(event)
        self._on_history_changed()
        self._on_export_history_changed()

        # Size overlay click buttons to fill their parent cards
        for card in self.findChildren(QFrame):
            btn = getattr(card, "_click_btn", None)
            if btn is not None:
                btn.setGeometry(card.rect())

    def resizeEvent(self, event) -> None:
        """Keep overlay click buttons sized to their parent cards."""
        super().resizeEvent(event)
        for card in self.findChildren(QFrame):
            btn = getattr(card, "_click_btn", None)
            if btn is not None:
                btn.setGeometry(card.rect())
