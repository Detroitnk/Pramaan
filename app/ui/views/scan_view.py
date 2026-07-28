"""Scan view -- the primary functional feature.

Implements the Folder Hash Scan workflow from the project brief:

    New Scan -> pick folder (native dialog or drag & drop) -> choose algorithms
    -> Start Scan -> live progress (current file, count, elapsed, ETA) ->
    results table -> Export button (disabled placeholder).

The view owns no business logic: it validates input, calls
:class:`~app.services.scan_service.DesktopScanService`, and renders progress and
results delivered back through service callbacks (marshaled to the UI thread by
the event bus). It never hashes anything itself.

v1.1.0: context menu copy, double-click Hash Details dialog, toast feedback.
"""

from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal, QTimer
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from folderhash.models import HashResult

from app.config import AfterScanAction, DesktopConfig
from app.constants import ANIM_SUCCESS_TRANSITION_MS, VIEW_EXPORT
from app.models.progress import ProgressEvent
from app.models.scan_session import ScanSession, ScanSessionStatus
from app.services.scan_service import DesktopScanService
from app.ui.components.algorithm_picker import AlgorithmPicker
from app.ui.components.data_table import DataTable
from app.ui.components.progress_panel import ProgressPanel
from app.ui.dialogs.error_dialog import ErrorDialog
from app.ui.dialogs.hash_details_dialog import HashDetailsDialog
from app.ui.dialogs.completion_dialog import CompletionDialog
from app.ui.models.completion_summary import CompletionSummary
from app.ui.icons import make_icon, make_pixmap
from app.ui.themes.theme_manager import current_theme
from app.utils import validators
from app.utils.formatters import format_duration

logger = logging.getLogger(__name__)


class _DropZone(QFrame):
    """A folder input row that also accepts folders dropped from the OS."""

    folder_dropped = Signal(str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        t = current_theme()
        self.setProperty("role", "card")
        self.setAcceptDrops(True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(t.spacing.card_padding_h, t.spacing.card_padding_v, t.spacing.card_padding_h, t.spacing.card_padding_v)
        outer.setSpacing(t.spacing.field_gap)

        # Header.
        header = QHBoxLayout()
        header.setSpacing(t.spacing.sm)
        icon_label = QLabel()
        icon_label.setPixmap(make_pixmap("folder-open", tone="accent", size=t.sizing.icon_ml))
        header.addWidget(icon_label)
        title = QLabel("Target Folder")
        title.setProperty("role", "h3")
        header.addWidget(title)
        header.addStretch(1)
        outer.addLayout(header)

        # Input row.
        input_row = QHBoxLayout()
        input_row.setSpacing(t.spacing.sm)

        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText(
            "Select a file or folder to scan, or drag one here from your file manager"
        )
        input_row.addWidget(self.path_edit, 1)

        self.browse_btn = QPushButton("  Browse Folder")
        self.browse_btn.setIcon(make_icon("folder", tone="primary", size=t.sizing.icon_md))
        self.browse_btn.setIconSize(QSize(t.sizing.icon_md, t.sizing.icon_md))
        self.browse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        input_row.addWidget(self.browse_btn)

        self.browse_file_btn = QPushButton("  Browse File")
        self.browse_file_btn.setIcon(make_icon("file-text", tone="primary", size=t.sizing.icon_md))
        self.browse_file_btn.setIconSize(QSize(t.sizing.icon_md, t.sizing.icon_md))
        self.browse_file_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        input_row.addWidget(self.browse_file_btn)
        outer.addLayout(input_row)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:  # noqa: N802
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.isLocalFile() and Path(url.toLocalFile()).exists():
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dropEvent(self, event: QDropEvent) -> None:  # noqa: N802
        for url in event.mimeData().urls():
            if url.isLocalFile():
                path = url.toLocalFile()
                # SCAN-001: accept a single file or a folder.
                if Path(path).is_dir() or Path(path).is_file():
                    self.path_edit.setText(path)
                    self.folder_dropped.emit(path)
                    event.acceptProposedAction()
                    return
        event.ignore()


class ScanView(QWidget):
    """Folder Hash Scan screen."""

    #: Emitted when a scan finishes so the main window can update dashboard/status.
    scan_completed = Signal(ScanSession)
    #: Emitted on progress so the main window can reflect it in the status bar.
    scan_progressed = Signal(ProgressEvent)
    #: Emitted when a scan starts (carries the folder name).
    scan_started = Signal(str)
    #: Emitted when text is copied (description for toast).
    toast_requested = Signal(str)
    #: Emitted when user clicks Export (v1.1.0 Milestone 4).
    export_requested = Signal()
    #: Emitted when the view wants the main window to switch to another view
    #: (carries the target VIEW_* id). Used for the "Open Export Center"
    #: after-scan action (SET-002).
    navigate_requested = Signal(str)

    def __init__(
        self,
        scan_service: DesktopScanService,
        config: DesktopConfig,
        config_service: ConfigService = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._service = scan_service
        self._config = config
        self._config_service = config_service
        self._session: ScanSession | None = None

        # Wrap everything in a scroll area for comfortable use on smaller screens.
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

        # -- Page header --
        header = QHBoxLayout()
        header.setSpacing(t.spacing.section_gap)
        title_col = QVBoxLayout()
        title_col.setSpacing(t.spacing.xs)
        title = QLabel("Folder Hash Scan")
        title.setProperty("role", "h1")
        title_col.addWidget(title)
        subtitle = QLabel("Select a folder, pick algorithms, and hash every file")
        subtitle.setProperty("role", "secondary")
        title_col.addWidget(subtitle)
        header.addLayout(title_col, 1)
        root.addLayout(header)

        # -- Configuration section (folder + algorithms + start) --------------
        self._drop_zone = _DropZone()
        self._drop_zone.browse_btn.clicked.connect(self._on_browse)
        self._drop_zone.browse_file_btn.clicked.connect(self._on_browse_file)
        root.addWidget(self._drop_zone)

        self._algorithm_picker = AlgorithmPicker(
            available=self._service.get_algorithm_names(),
            preselected=self._config.default_algorithms or ["SHA256"],
        )
        root.addWidget(self._algorithm_picker)

        # Action buttons.
        actions = QHBoxLayout()
        actions.setSpacing(t.spacing.md)
        self._start_btn = QPushButton("  Start Scan")
        self._start_btn.setProperty("variant", "primary")
        self._start_btn.setIcon(make_icon("folder-scan", tone="on_accent", size=t.sizing.icon_ml))
        self._start_btn.setIconSize(QSize(t.sizing.icon_ml, t.sizing.icon_ml))
        self._start_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._start_btn.setToolTip("Start scanning the selected directory")
        self._start_btn.clicked.connect(self._on_start)
        actions.addWidget(self._start_btn)
        actions.addStretch(1)
        self._export_btn = QPushButton("  Export")
        self._export_btn.setIcon(make_icon("download", size=t.sizing.icon_md))
        self._export_btn.setIconSize(QSize(t.sizing.icon_md, t.sizing.icon_md))
        self._export_btn.setEnabled(False)
        self._export_btn.setToolTip("Export — complete a scan first")
        self._export_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._export_btn.clicked.connect(lambda: self.export_requested.emit())
        actions.addWidget(self._export_btn)
        root.addLayout(actions)

        # -- Results / progress stack -----------------------------------------
        self._progress_panel = ProgressPanel()
        self._progress_panel.cancel_requested.connect(self._on_cancel)
        self._progress_panel.setVisible(False)
        root.addWidget(self._progress_panel)

        self._completion_dialog = CompletionDialog(self.window(), config_service=self._config_service)
        self._completion_dialog.action_export.connect(self._on_hub_export)
        self._completion_dialog.action_view_results.connect(self._on_hub_view_results)

        self._results_table = DataTable()
        self._results_table.text_copied.connect(self._on_text_copied)
        self._results_table.details_requested.connect(self._on_details_requested)
        root.addWidget(self._results_table, 1)

        # Tab order: source -> algorithms -> start -> export
        QWidget.setTabOrder(self._drop_zone.browse_btn, self._algorithm_picker)
        QWidget.setTabOrder(self._algorithm_picker, self._start_btn)
        QWidget.setTabOrder(self._start_btn, self._export_btn)

    def update_config(self, config: DesktopConfig) -> None:
        """Update local state from new configuration."""
        self._config = config
        if config.default_algorithms:
            self._algorithm_picker.set_selected(config.default_algorithms)

    # -- Folder selection -----------------------------------------------------
    def _on_browse(self) -> None:
        path = QFileDialog.getExistingDirectory(
            self.window(), "Select Folder to Scan", self._drop_zone.path_edit.text()
        )
        if path:
            self._drop_zone.path_edit.setText(path)

    def _on_browse_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self.window(), "Select File to Scan", self._drop_zone.path_edit.text()
        )
        if path:
            self._drop_zone.path_edit.setText(path)

    def prefill_and_focus(self) -> None:
        """Focus the folder input (used when navigating in via New Scan)."""
        self._drop_zone.path_edit.setFocus()

    # -- Start / cancel -------------------------------------------------------
    def _on_start(self) -> None:
        if self._service.is_scanning():
            return
        try:
            folder = validators.validate_scan_target(self._drop_zone.path_edit.text())
            algorithms = validators.validate_algorithms(
                self._algorithm_picker.selected_algorithms(),
                self._service.get_algorithm_names(),
            )
        except validators.ValidationError as exc:
            ErrorDialog.show_error(
                self,
                message="Cannot start the scan",
                detail=str(exc),
                recovery="Choose a valid folder and at least one algorithm, then try again.",
            )
            return

        self._results_table.clear()
        self._progress_panel.setVisible(True)
        self._progress_panel.reset(total_files=0, total_bytes=0)
        self._set_running(True)

        try:
            self._session = self._service.start_scan(
                folder=str(folder),
                algorithms=algorithms,
                exclude_patterns=self._config.default_exclude_patterns,
                chunk_size=self._config.default_chunk_size,
                sort_key=self._config.default_sort_key,
                collect_stats=self._config.collect_stats,
                follow_symlinks=self._config.follow_symlinks,
                scan_hidden_files=self._config.scan_hidden_files,
                max_file_size=self._config.max_file_size,
                max_workers=self._config.max_worker_threads,
                on_progress=self._on_progress,
                on_complete=self._on_complete,
                on_error=self._on_error,
            )
        except (RuntimeError, Exception) as exc:  # noqa: BLE001 - surface to user
            self._set_running(False)
            self._progress_panel.setVisible(False)
            ErrorDialog.show_error(
                self,
                message="Cannot start the scan",
                detail=str(exc),
                recovery="Please try again.",
                code="FH-2000",
            )
            return

        self.scan_started.emit(folder.name)

    def _on_cancel(self) -> None:
        if self._completion_dialog.isVisible():
            self._completion_dialog.hide()
            
        if self._session is not None:
            self._service.cancel_scan(self._session.session_id)
            self._progress_panel.set_active(False)
            self._progress_panel.set_finished_label("Cancelling...")

    # -- Service callbacks (already on the UI thread via the event bus) -------
    def _on_progress(self, event: ProgressEvent) -> None:
        # The first progress event carries the true totals; keep the panel in sync.
        if event.total and self._progress_panel_needs_totals(event):
            self._progress_panel.reset(event.total, event.total_bytes)
        self._progress_panel.update_progress(event)
        self.scan_progressed.emit(event)

    def _progress_panel_needs_totals(self, event: ProgressEvent) -> bool:
        return event.processed <= 1

    def _on_complete(self, session: ScanSession) -> None:
        self._set_running(False)
        self._session = session
        self._results_table.set_results(session.results, session.algorithms)

        if session.status is ScanSessionStatus.CANCELLED:
            self._progress_panel.set_active(False)
            self._progress_panel.set_finished_label(
                f"Scan cancelled. {session.processed:,} of "
                f"{session.total_files:,} files processed."
            )
            self.scan_completed.emit(session)
        else:
            summary = session.summary
            elapsed = format_duration(summary.elapsed_seconds) if summary else ""
            hashed = summary.files_hashed if summary else session.processed
            errors = summary.errors if summary else 0
            self._progress_panel.set_active(False)
            self._progress_panel.set_finished_label(
                f"Scan complete: {hashed:,} files hashed"
                + (f", {errors} error(s)" if errors else "")
                + (f" in {elapsed}" if elapsed else "")
            )
            
            # Emit completed so history saves and toast triggers
            self.scan_completed.emit(session)

            if session.status is ScanSessionStatus.COMPLETE and summary:
                self._progress_panel.set_success_state(True)
                
                after_action = getattr(
                    self._config, "after_scan_action", AfterScanAction.SHOW_HUB
                )
                if after_action == AfterScanAction.SHOW_HUB:
                    try:
                        self._completion_summary = CompletionSummary.from_session(session)
                        QTimer.singleShot(ANIM_SUCCESS_TRANSITION_MS, self._show_completion_hub)
                    except Exception:
                        logger.exception("Failed to initialize Completion Dialog. Falling back to default UI.")
                elif after_action == AfterScanAction.OPEN_EXPORT:
                    # SET-002: honor the "Open Export Center" preference.
                    QTimer.singleShot(
                        ANIM_SUCCESS_TRANSITION_MS,
                        lambda: self.navigate_requested.emit(VIEW_EXPORT),
                    )

    def _show_completion_hub(self) -> None:
        if not self._session or self._session.status != ScanSessionStatus.COMPLETE:
            return
            
        # DO NOT hide self._progress_panel here. It remains green underneath.
        self._completion_dialog.show_dialog(self._completion_summary)
        logger.info("CompletionDialog shown.")

    def _on_error(self, message: str) -> None:
        self._set_running(False)
        self._progress_panel.set_active(False)
        self._progress_panel.set_finished_label("Scan failed.")
        ErrorDialog.show_error(
            self,
            message="The scan could not be completed",
            detail=message,
            recovery="Check that the folder is accessible and try again.",
            code="FH-2004",
        )

    # -- State ----------------------------------------------------------------
    def _set_running(self, running: bool) -> None:
        if running:
            # Hide dialog if visible
            self._completion_dialog.hide()
            self._progress_panel.setVisible(True)
            self._progress_panel.set_success_state(False)
            
        self._start_btn.setEnabled(not running)
        self._drop_zone.browse_btn.setEnabled(not running)
        self._drop_zone.path_edit.setEnabled(not running)
        self._algorithm_picker.set_enabled(not running)

    # -- Copy / details (v1.1.0) ---------------------------------------------
    def _on_text_copied(self, description: str) -> None:
        """Forward copy events to the toast system."""
        self.toast_requested.emit(description)

    def _on_details_requested(self, result: object) -> None:
        """Open the Hash Details dialog for the given result."""
        if not isinstance(result, HashResult):
            return
        dialog = HashDetailsDialog(result, self.window())
        dialog.copied.connect(lambda desc: self.toast_requested.emit(desc))
        dialog.show()
        
    # -- Completion Hub Handlers ---------------------------------------------
    def _on_hub_export(self, session_id: str) -> None:
        logger.info("CompletionHub: Navigate to Export.")
        self._completion_dialog.close()
        QTimer.singleShot(0, self.export_requested.emit)
        
    def _on_hub_view_results(self) -> None:
        logger.info("CompletionDialog: Dismissing to view results.")
        self._completion_dialog.fade_out()
        # Ensure focus is restored to the results table
        self._results_table.setFocus()
