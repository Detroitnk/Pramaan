"""Export view — professional export management screen.

Replaces the placeholder with a functional view that provides quick access
to the Export Center dialog and shows export status.  The view itself does
not perform exports — it delegates to :class:`ExportDialog` which uses
:class:`ExportService`.

v1.1.0 Milestone 4: Professional Export Center.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from PySide6.QtGui import QPainter, QFontMetrics
from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.models.scan_session import ScanSession
from app.services.export_history_service import ExportHistoryService
from app.ui.icons import make_icon, make_pixmap
from app.ui.themes.theme_manager import current_theme

logger = logging.getLogger(__name__)


class ElidedLabel(QLabel):
    """A label that automatically elides text if it doesn't fit."""
    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self._text = text
        self.setToolTip(text)

    def setText(self, text: str) -> None:
        self._text = text
        self.setToolTip(text)
        super().setText(text)

    def minimumSizeHint(self) -> QSize:
        return QSize(10, super().minimumSizeHint().height())

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        metrics = self.fontMetrics()
        elided = metrics.elidedText(self._text, Qt.TextElideMode.ElideMiddle, self.width())
        painter.drawText(self.rect(), self.alignment(), elided)


class ExportView(QWidget):
    """Export management view with Export Center launcher.

    Signals:
        toast_requested: Emitted to show a toast notification.
        export_requested: Emitted when the user wants to open the Export Center.
    """

    toast_requested = Signal(str, str)
    export_requested = Signal()

    def __init__(self, export_history_service: ExportHistoryService | None = None, parent=None) -> None:
        super().__init__(parent)
        self._session: ScanSession | None = None
        self._recent_exports: list[dict] = []
        self._export_history = export_history_service

        if self._export_history:
            self._export_history.add_listener(self._on_export_history_changed)
            self.destroyed.connect(self._cleanup_listener)


        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll_content = QWidget()
        scroll.setWidget(scroll_content)

        wrapper = QVBoxLayout(self)
        wrapper.setContentsMargins(0, 0, 0, 0)
        wrapper.addWidget(scroll)

        t = current_theme()
        root = QVBoxLayout(scroll_content)
        root.setContentsMargins(t.spacing.content_margin, t.spacing.content_margin, t.spacing.content_margin, t.spacing.content_margin)
        root.setSpacing(t.spacing.section_gap)

        # -- Page header -------------------------------------------------------
        header = QVBoxLayout()
        # Defer exception: Spacing 4 has no semantic token
        header.setSpacing(4)
        title = QLabel("Export")
        title.setProperty("role", "h1")
        header.addWidget(title)
        subtitle = QLabel(
            "Export scan results and duplicate analysis in multiple formats"
        )
        subtitle.setProperty("role", "secondary")
        header.addWidget(subtitle)
        root.addLayout(header)

        # -- Hero card: open export center ------------------------------------
        hero = QFrame()
        hero.setProperty("role", "card")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(t.spacing.card_padding_h, t.spacing.card_padding_v, t.spacing.card_padding_h, t.spacing.card_padding_v)
        # Defer exception: Spacing 14 has no semantic token
        hero_layout.setSpacing(14)

        hero_header = QHBoxLayout()
        hero_header.setSpacing(t.spacing.field_gap)
        hero_icon = QLabel()
        # Defer exception: Size 24 has no semantic token yet
        hero_icon.setPixmap(make_pixmap("download", tone="accent", size=24))
        hero_header.addWidget(hero_icon)
        hero_title = QLabel("Export Center")
        hero_title.setProperty("role", "h2")
        hero_header.addWidget(hero_title)
        hero_header.addStretch()
        hero_layout.addLayout(hero_header)

        hero_desc = QLabel(
            "Configure export source, format, metadata, and destination. "
            "Supports TXT, CSV, JSON, and HTML with professional formatting."
        )
        hero_desc.setProperty("role", "secondary")
        hero_desc.setWordWrap(True)
        hero_layout.addWidget(hero_desc)

        self._open_btn = QPushButton("  Open Export Center")
        self._open_btn.setProperty("variant", "primary")
        self._open_btn.setIcon(make_icon("download", tone="on_accent", size=t.sizing.icon_md))
        self._open_btn.setIconSize(QSize(t.sizing.icon_md, t.sizing.icon_md))
        self._open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._open_btn.setEnabled(False)
        self._open_btn.clicked.connect(self._on_open_export_center)
        hero_layout.addWidget(self._open_btn)

        root.addWidget(hero)

        # -- Format cards row -------------------------------------------------
        formats_label = QLabel("Available Formats")
        formats_label.setProperty("role", "h3")
        root.addWidget(formats_label)

        formats_row = QHBoxLayout()
        # Defer exception: Spacing 12 has no semantic token
        formats_row.setSpacing(12)

        format_data = [
            ("PDF Report", "Professional verification report\nRecommended"),
            ("DOCX Report", "Editable report"),
            ("CSV Export", "Spreadsheet export"),
            ("Advanced", "Configure advanced export options"),
        ]

        for fmt_name, desc in format_data:
            fmt_card = QFrame()
            fmt_card.setProperty("role", "tile")
            fmt_card.setCursor(Qt.CursorShape.PointingHandCursor)
            fmt_card.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            
            # ERB-PHASE1-VERIFICATION-001: Click handler with debouncing and context tracking
            def make_handler(name=fmt_name, card=fmt_card):
                def handler(event=None):
                    if getattr(self, "_dialog_open", False):
                        return
                    
                    self._dialog_open = True
                    try:
                        self.pending_format_text = name
                        self.export_requested.emit()
                    finally:
                        self._dialog_open = False
                return handler
            
            click_handler = make_handler()
            fmt_card.mousePressEvent = click_handler
            
            def make_key_handler(handler_func, card=fmt_card):
                def key_handler(event):
                    if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
                        handler_func()
                    else:
                        QFrame.keyPressEvent(card, event)
                return key_handler
                
            fmt_card.keyPressEvent = make_key_handler(click_handler)
            fmt_card.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            fmt_card.setAccessibleName(fmt_name)
            fmt_card.setAccessibleDescription(desc)
            
            fmt_layout = QVBoxLayout(fmt_card)
            # Defer exception: Margins 20, 16 have no semantic token
            fmt_layout.setContentsMargins(20, 16, 20, 16)
            fmt_layout.setSpacing(t.spacing.field_gap)

            # Recommend badge for PDF
            header_layout = QHBoxLayout()
            # Defer exception: Spacing 8 has no semantic token
            header_layout.setSpacing(8)
            name = QLabel(fmt_name)
            name.setProperty("role", "h3")
            header_layout.addWidget(name)
            
            if fmt_name == "PDF Report":
                badge = QLabel("RECOMMENDED")
                badge.setProperty("role", "chip")
                header_layout.addWidget(badge)
                
            header_layout.addStretch()
            fmt_layout.addLayout(header_layout)

            description = QLabel(desc)
            description.setProperty("role", "muted")
            description.setWordWrap(True)
            fmt_layout.addWidget(description)

            formats_row.addWidget(fmt_card)

        root.addLayout(formats_row)

        # -- Recent exports section -------------------------------------------
        self._recent_card = QFrame()
        self._recent_card.setProperty("role", "card")
        recent_layout = QVBoxLayout(self._recent_card)
        # Defer exception: Margins 20, 16 have no semantic token
        recent_layout.setContentsMargins(20, 16, 20, 16)
        # Defer exception: Spacing 8 has no semantic token
        recent_layout.setSpacing(8)

        recent_header = QHBoxLayout()
        # Defer exception: Spacing 8 has no semantic token
        recent_header.setSpacing(8)
        recent_icon = QLabel()
        recent_icon.setPixmap(make_pixmap("clock", tone="accent", size=t.sizing.icon_md))
        recent_header.addWidget(recent_icon)
        recent_title = QLabel("Recent Exports")
        recent_title.setProperty("role", "h3")
        recent_header.addWidget(recent_title)
        recent_header.addStretch()
        recent_layout.addLayout(recent_header)

        sep = QFrame()
        sep.setProperty("role", "separator")
        sep.setFixedHeight(1)
        recent_layout.addWidget(sep)

        self._recent_list_layout = QVBoxLayout()
        # Defer exception: Spacing 4 has no semantic token
        self._recent_list_layout.setSpacing(4)
        recent_layout.addLayout(self._recent_list_layout)

        self._recent_empty = QWidget()
        empty_layout = QVBoxLayout(self._recent_empty)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.setSpacing(t.spacing.section_gap)
        
        icon = QLabel()
        icon.setPixmap(make_pixmap("file-text", tone="muted", size=t.sizing.icon_xxl))
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(icon)
        
        lbl = QLabel("No exported reports")
        lbl.setProperty("role", "secondary")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(lbl)
        
        self._recent_list_layout.addWidget(self._recent_empty)

        root.addWidget(self._recent_card)

        # -- Empty state (shown when no scan) ---------------------------------
        self._empty_label = QLabel(
            "Complete a scan first to enable export features."
        )
        self._empty_label.setProperty("role", "secondary")
        self._empty_label.setWordWrap(True)
        self._empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self._empty_label)

        root.addStretch(1)
        self._update_state()
        self._load_history_from_service()

    def set_scan_session(self, session: ScanSession) -> None:
        """Update the view with a completed scan session."""
        self._session = session
        self._update_state()

    def add_recent_export(self, result) -> None:
        """Record a completed export for the recent list."""
        from app.services.export_service import ExportResult

        if not isinstance(result, ExportResult) or not result.success:
            return

        # If persistent history service is present, it handles updates.
        if self._export_history:
            return

        self._recent_exports.insert(0, {
            "format": result.format_name,
            "count": result.file_count,
            "path": str(result.file_path),
            "size": result.file_size_bytes,
        })
        # Keep max 10 recent.
        self._recent_exports = self._recent_exports[:10]
        self._update_recent_list()

    @property
    def session(self) -> ScanSession | None:
        """The current scan session (if any)."""
        return self._session

    def _update_state(self) -> None:
        """Update button states based on data availability."""
        has_session = self._session is not None
        self._open_btn.setEnabled(has_session)
        self._empty_label.setVisible(not has_session)

    def _on_open_export_center(self) -> None:
        """Emit signal to open the export dialog (handled by MainWindow)."""
        self.export_requested.emit()

    def _update_recent_list(self) -> None:
        """Refresh the recent exports display."""
        t = current_theme()
        # Clear existing.
        while self._recent_list_layout.count():
            item = self._recent_list_layout.takeAt(0)
            if item.widget():
                if item.widget() is self._recent_empty:
                    item.widget().setParent(None)
                else:
                    item.widget().deleteLater()
            elif item.layout():
                # For safety, though here we add QWidget containers.
                pass

        if not self._recent_exports:
            self._recent_empty.setVisible(True)
            self._recent_list_layout.addWidget(self._recent_empty)
            return
            
        self._recent_empty.setVisible(False)

        from app.utils.formatters import format_size

        for entry in self._recent_exports:
            row = QHBoxLayout()
            row.setSpacing(t.spacing.field_gap)

            # Type
            fmt_label = QLabel(entry["format"])
            fmt_label.setProperty("role", "chip")
            fmt_label.setFixedWidth(60)
            fmt_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            row.addWidget(fmt_label)

            # Name & Location
            name_layout = QVBoxLayout()
            # Defer exception: Spacing 2 has no semantic token
            name_layout.setSpacing(2)
            name_label = ElidedLabel(entry["file_name"])
            name_label.setProperty("role", "mono")
            dest_label = ElidedLabel(entry["destination"])
            dest_label.setProperty("role", "muted")
            name_layout.addWidget(name_label)
            name_layout.addWidget(dest_label)
            row.addLayout(name_layout, 1)

            # Date & Time
            try:
                from app.utils import time_utils
                date_str = time_utils.format_display_date(entry["timestamp"])
                time_str = time_utils.format_display_time(entry["timestamp"])
            except Exception:
                date_str = "Unknown"
                time_str = "Unknown"
                
            dt_layout = QVBoxLayout()
            # Defer exception: Spacing 2 has no semantic token
            dt_layout.setSpacing(2)
            date_label = QLabel(date_str)
            date_label.setProperty("role", "muted")
            time_label = QLabel(time_str)
            time_label.setProperty("role", "muted")
            dt_layout.addWidget(date_label)
            dt_layout.addWidget(time_label)
            row.addLayout(dt_layout)

            # Size
            size_label = QLabel(format_size(entry["size"]))
            size_label.setProperty("role", "muted")
            size_label.setFixedWidth(70)
            row.addWidget(size_label)

            # Actions
            actions_layout = QHBoxLayout()
            # Defer exception: Spacing 4 has no semantic token
            actions_layout.setSpacing(4)
            
            fm = self.fontMetrics()
            min_dim = int(fm.height() * 1.5)

            # Open Report
            open_report_btn = QPushButton()
            open_report_btn.setIcon(make_icon("file-text", tone="muted", size=t.sizing.icon_sm))
            open_report_btn.setIconSize(QSize(t.sizing.icon_sm, t.sizing.icon_sm))
            open_report_btn.setMinimumSize(min_dim, min_dim)
            open_report_btn.setProperty("variant", "ghost")
            open_report_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            open_report_btn.setToolTip("Open report")
            report_path = entry["file_path"]
            open_report_btn.clicked.connect(
                lambda checked=False, p=report_path: self._open_path(p)
            )
            actions_layout.addWidget(open_report_btn)

            # Open Folder
            open_folder_btn = QPushButton()
            open_folder_btn.setIcon(make_icon("folder-open", tone="muted", size=t.sizing.icon_sm))
            open_folder_btn.setIconSize(QSize(t.sizing.icon_sm, t.sizing.icon_sm))
            open_folder_btn.setMinimumSize(min_dim, min_dim)
            open_folder_btn.setProperty("variant", "ghost")
            open_folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            open_folder_btn.setToolTip("Open folder")
            folder_path = entry["destination"]
            open_folder_btn.clicked.connect(
                lambda checked=False, p=folder_path: self._open_path(p)
            )
            actions_layout.addWidget(open_folder_btn)

            # Remove History
            remove_btn = QPushButton()
            remove_btn.setIcon(make_icon("trash-2", tone="destructive", size=t.sizing.icon_sm))
            remove_btn.setIconSize(QSize(t.sizing.icon_sm, t.sizing.icon_sm))
            remove_btn.setMinimumSize(min_dim, min_dim)
            remove_btn.setProperty("variant", "ghost")
            remove_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            remove_btn.setToolTip("Remove from history")
            export_id = entry["export_id"]
            remove_btn.clicked.connect(
                lambda checked=False, eid=export_id: self._remove_history(eid)
            )
            actions_layout.addWidget(remove_btn)

            row.addLayout(actions_layout)

            container = QWidget()
            container.setLayout(row)
            self._recent_list_layout.addWidget(container)

    @staticmethod
    def _open_path(path: str) -> None:
        """Open a file or folder using the default OS handler."""
        if Path(path).exists():
            os.startfile(path)  # noqa: S606 — Windows-only, intentional

    def _remove_history(self, export_id: str) -> None:
        """Remove a specific entry from history."""
        if self._export_history:
            self._export_history.remove_entry(export_id)

    def _load_history_from_service(self) -> None:
        """Load history from the persistent service into self._recent_exports."""
        if not self._export_history:
            return
        self._recent_exports = []
        for entry in self._export_history.list_entries():
            # Construct a preview path using the first filename
            file_path = Path(entry.destination) / entry.filenames[0] if (entry.filenames and entry.destination) else Path(entry.destination)
            self._recent_exports.append({
                "export_id": entry.export_id,
                "format": entry.formats[0].value.upper() if entry.formats else "UNKNOWN",
                "file_name": file_path.name,
                "destination": str(Path(entry.destination)),
                "file_path": str(file_path),
                "size": entry.total_size_bytes,
                "timestamp": entry.timestamp,
            })
        # Limit to 10 for UI layout neatness
        self._recent_exports = self._recent_exports[:10]
        self._update_recent_list()

    def _on_export_history_changed(self) -> None:
        """Callback invoked when the persistent export history changes."""
        self._load_history_from_service()

    def _cleanup_listener(self) -> None:
        """Deregister the history listener when the view is destroyed."""
        if self._export_history:
            self._export_history.remove_listener(self._on_export_history_changed)
