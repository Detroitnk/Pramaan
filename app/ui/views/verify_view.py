"""Verify view -- the primary verification feature.

Implements the Folder Hash Verification workflow:
    Verify -> pick manifest (.json) -> pick target folder ->
    Start Verification -> live progress (current file, count, elapsed, ETA) ->
    results table -> Export button.
"""

from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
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

from folderhash.manifest import ManifestLoader
from folderhash.exceptions import FolderHashError
from folderhash.verification.verifier import FileVerifyResult, FileVerifyStatus

from app.models.progress import ProgressEvent
from app.models.verification_session import VerificationSession, VerificationSessionStatus
from app.services.verification_service import VerificationService
from app.ui.components.verification_table import VerificationDataTable
from app.ui.components.progress_panel import ProgressPanel
from app.ui.dialogs.error_dialog import ErrorDialog
from app.ui.dialogs.hash_details_dialog import HashDetailsDialog
from app.ui.icons import make_icon, make_pixmap
from app.ui.themes.theme_manager import current_theme
from app.utils import validators
from app.utils.formatters import format_duration

logger = logging.getLogger(__name__)


class _FolderDropZone(QFrame):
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
        # Defer exception: Spacing 8 has no semantic layout token.
        header.setSpacing(8)
        icon_label = QLabel()
        icon_label.setPixmap(make_pixmap("folder-open", tone="accent", size=t.sizing.icon_ml))
        header.addWidget(icon_label)
        title = QLabel("Folder to Verify")
        title.setProperty("role", "h3")
        header.addWidget(title)
        header.addStretch(1)
        outer.addLayout(header)

        # Input row.
        input_row = QHBoxLayout()
        # Defer exception: Spacing 8 has no semantic layout token.
        input_row.setSpacing(8)

        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText(
            "Select the folder to verify, or drag one here"
        )
        input_row.addWidget(self.path_edit, 1)

        self.browse_btn = QPushButton("  Browse")
        self.browse_btn.setIcon(make_icon("folder", tone="primary", size=t.sizing.icon_md))
        self.browse_btn.setIconSize(QSize(t.sizing.icon_md, t.sizing.icon_md))
        self.browse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        input_row.addWidget(self.browse_btn)
        outer.addLayout(input_row)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.isLocalFile() and Path(url.toLocalFile()).is_dir():
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dropEvent(self, event: QDropEvent) -> None:
        for url in event.mimeData().urls():
            if url.isLocalFile():
                path = url.toLocalFile()
                if Path(path).is_dir():
                    self.path_edit.setText(path)
                    self.folder_dropped.emit(path)
                    event.acceptProposedAction()
                    return
        event.ignore()


class _FileDropZone(QFrame):
    """A file input row that also accepts files dropped from the OS."""

    file_dropped = Signal(str)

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
        # Defer exception: Spacing 8 has no semantic layout token.
        header.setSpacing(8)
        icon_label = QLabel()
        icon_label.setPixmap(make_pixmap("file-document", tone="accent", size=t.sizing.icon_ml))
        header.addWidget(icon_label)
        title = QLabel("Reference Report")
        title.setProperty("role", "h3")
        header.addWidget(title)
        header.addStretch(1)
        outer.addLayout(header)

        # Input row.
        input_row = QHBoxLayout()
        # Defer exception: Spacing 8 has no semantic layout token.
        input_row.setSpacing(8)

        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText(
            "Browse or drag your previously exported Pramaan report here"
        )
        input_row.addWidget(self.path_edit, 1)

        self.browse_btn = QPushButton("  Browse")
        self.browse_btn.setIcon(make_icon("file", tone="primary", size=t.sizing.icon_md))
        self.browse_btn.setIconSize(QSize(t.sizing.icon_md, t.sizing.icon_md))
        self.browse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        input_row.addWidget(self.browse_btn)
        outer.addLayout(input_row)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.isLocalFile() and Path(url.toLocalFile()).is_file():
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dropEvent(self, event: QDropEvent) -> None:
        for url in event.mimeData().urls():
            if url.isLocalFile():
                path = url.toLocalFile()
                if Path(path).is_file():
                    self.path_edit.setText(path)
                    self.file_dropped.emit(path)
                    event.acceptProposedAction()
                    return
        event.ignore()


class VerifyView(QWidget):
    """Folder Hash Verify screen."""

    verify_completed = Signal(VerificationSession)
    verify_progressed = Signal(ProgressEvent)
    verify_started = Signal(str)
    toast_requested = Signal(str)
    export_requested = Signal()

    def __init__(
        self,
        verification_service: VerificationService,
        config: DesktopConfig,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._service = verification_service
        self._config = config
        self._session: VerificationSession | None = None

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
        # Defer exception: Spacing 4 has no semantic layout token.
        title_col.setSpacing(4)
        title = QLabel("Verify Folder Integrity")
        title.setProperty("role", "h1")
        title_col.addWidget(title)
        subtitle = QLabel("Compare a folder against a previously exported Pramaan report to verify that no files have been modified, removed, or added.")
        subtitle.setProperty("role", "secondary")
        title_col.addWidget(subtitle)
        header.addLayout(title_col, 1)
        root.addLayout(header)

        # -- Configuration section --------------
        self._manifest_zone = _FileDropZone()
        self._manifest_zone.browse_btn.clicked.connect(self._on_browse_manifest)
        root.addWidget(self._manifest_zone)

        # -- Manifest Metadata / Validation Panel --
        self._manifest_info = QFrame()
        self._manifest_info.setProperty("role", "card")
        self._manifest_info.setVisible(False)
        info_layout = QVBoxLayout(self._manifest_info)
        info_layout.setContentsMargins(t.spacing.card_padding_h, t.spacing.card_padding_v, t.spacing.card_padding_h, t.spacing.card_padding_v)
        info_layout.setSpacing(t.spacing.inline_gap)
        
        self._info_title = QLabel()
        self._info_title.setProperty("role", "h3")
        info_layout.addWidget(self._info_title)
        
        self._info_text = QLabel()
        self._info_text.setProperty("role", "secondary")
        self._info_text.setWordWrap(True)
        info_layout.addWidget(self._info_text)
        
        root.addWidget(self._manifest_info)
        
        self._manifest_zone.path_edit.textChanged.connect(self._inspect_manifest)
        self._manifest_zone.file_dropped.connect(self._inspect_manifest)

        self._folder_zone = _FolderDropZone()
        self._folder_zone.browse_btn.clicked.connect(self._on_browse_folder)
        root.addWidget(self._folder_zone)

        # Action buttons.
        actions = QHBoxLayout()
        # Defer exception: Spacing 12 has no semantic layout token.
        actions.setSpacing(12)
        self._start_btn = QPushButton("  Verify Folder")
        self._start_btn.setProperty("variant", "primary")
        self._start_btn.setIcon(make_icon("shield-check", tone="on_accent", size=t.sizing.icon_ml))
        self._start_btn.setIconSize(QSize(t.sizing.icon_ml, t.sizing.icon_ml))
        self._start_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._start_btn.clicked.connect(self._on_start)
        actions.addWidget(self._start_btn)
        actions.addStretch(1)
        self._export_btn = QPushButton("  Export")
        self._export_btn.setIcon(make_icon("download", size=t.sizing.icon_md))
        self._export_btn.setIconSize(QSize(t.sizing.icon_md, t.sizing.icon_md))
        self._export_btn.setEnabled(False)
        self._export_btn.setToolTip("Export — complete a verification first")
        self._export_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._export_btn.clicked.connect(lambda: self.export_requested.emit())
        actions.addWidget(self._export_btn)
        root.addLayout(actions)

        # -- Results / progress stack -----------------------------------------
        self._progress_panel = ProgressPanel()
        self._progress_panel.cancel_requested.connect(self._on_cancel)
        self._progress_panel.setVisible(False)
        root.addWidget(self._progress_panel)

        self._results_table = VerificationDataTable()
        self._results_table.text_copied.connect(self._on_text_copied)
        self._results_table.details_requested.connect(self._on_details_requested)
        root.addWidget(self._results_table, 1)

    def update_config(self, config: DesktopConfig) -> None:
        """Update local state from new configuration."""
        self._config = config

    def _on_browse_manifest(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self.window(),
            "Select Reference Report",
            self._manifest_zone.path_edit.text(),
            "Pramaan Reports (*.pdf *.docx);;All Files (*)"
        )
        if path:
            self._manifest_zone.path_edit.setText(path)

    def _on_browse_folder(self) -> None:
        path = QFileDialog.getExistingDirectory(
            self.window(), "Select Target Folder", self._folder_zone.path_edit.text()
        )
        if path:
            self._folder_zone.path_edit.setText(path)

    def prefill_and_focus(self) -> None:
        self._manifest_zone.path_edit.setFocus()

    def _inspect_manifest(self, path: str) -> None:
        """Analyze the selected manifest and display metadata or friendly errors."""
        if not path or not Path(path).is_file():
            self._manifest_info.setVisible(False)
            return

        import json
        from folderhash.manifest import MANIFEST_VERSION

        # PDF/DOCX: extract embedded manifest first
        suffix = Path(path).suffix.lower()
        if suffix in (".pdf", ".docx"):
            try:
                from app.services.manifest_extractor import ManifestExtractor, ManifestExtractionError
                manifest_bytes = ManifestExtractor().extract(Path(path))
                doc = json.loads(manifest_bytes)
            except ManifestExtractionError as exc:
                self._show_manifest_error("Invalid Report", "This document does not contain valid verification data.")
                return
            except Exception as exc:
                self._show_manifest_error("Invalid Report", "Could not process this report.")
                return
        else:
            try:
                content = Path(path).read_text(encoding="utf-8")
                doc = json.loads(content)
            except (OSError, UnicodeDecodeError):
                self._show_manifest_error("Invalid Report", "This file type is not supported for verification.")
                return
            except json.JSONDecodeError:
                self._show_manifest_error("Invalid Report", "This file appears to be corrupted or invalid.")
                return
            
        if not isinstance(doc, dict):
            self._show_manifest_error("Invalid Report", "This file does not contain a valid report structure.")
            return

        # Check if it's a FolderHash Log Export rather than a Manifest
        if "export_type" in doc or "export_source" in doc or ("session" in doc and "results" in doc):
            self._show_manifest_error(
                "Unsupported Report Type",
                "This is an export log. Please select a full Verification Report."
            )
            return

        # Check for Manifest markers
        if "manifest_version" not in doc:
            self._show_manifest_error(
                "Invalid Report",
                "This is not a valid Pramaan verification report."
            )
            return

        if doc["manifest_version"] > MANIFEST_VERSION:
            self._show_manifest_error(
                "Unsupported Report Version",
                "This report uses a newer format. Please upgrade Pramaan to verify it."
            )
            return

        required = ["root", "algorithms", "files"]
        missing = [k for k in required if k not in doc]
        if missing:
            self._show_manifest_error(
                "Invalid Report",
                "This report is missing required verification data."
            )
            return

        # It appears to be a valid manifest. Display metadata.
        self._show_manifest_info(doc)

    def _show_manifest_error(self, title: str, text: str) -> None:
        self._info_title.setText(title)
        self._info_title.setProperty("role", "error")
        self._info_title.style().unpolish(self._info_title)
        self._info_title.style().polish(self._info_title)
        self._info_text.setText(text)
        self._manifest_info.setVisible(True)

    def _show_manifest_info(self, doc: dict) -> None:
        t = current_theme()
        self._info_title.setText("Reference Report")
        self._info_title.setProperty("role", "success")
        self._info_title.style().unpolish(self._info_title)
        self._info_title.style().polish(self._info_title)
        
        # Display metadata
        algos = ", ".join(doc.get("algorithms", []))
        date_str = doc.get("generated_at", "Unknown Date")
        try:
            from app.utils import time_utils
            date_str = time_utils.format_display_datetime(date_str)
        except Exception:
            pass
            
        file_count = len(doc.get("files", []))
        root_path = doc.get("root", "Unknown")
        
        lines = [
            f"<span style='color: {t.colors.status_success}; font-weight: bold;'>✓ Report Loaded Successfully</span><br/>",
            f"<b>Algorithm:</b> {algos} &nbsp;|&nbsp; <b>Created:</b> {date_str}",
            f"<b>Original Folder:</b> {root_path}",
            f"<b>Files to Verify:</b> {file_count:,}",
            f"<br/><span style='color: {t.colors.status_success};'>✓ Verification Data Valid</span>"
        ]
        self._info_text.setText("<br>".join(lines))
        self._manifest_info.setVisible(True)

    def _on_start(self) -> None:
        if self._service.is_verifying():
            return
        try:
            manifest_path = validators.validate_manifest_file(self._manifest_zone.path_edit.text())
            folder = validators.validate_folder(self._folder_zone.path_edit.text())

            # PDF/DOCX: extract embedded manifest, then load from bytes
            suffix = Path(str(manifest_path)).suffix.lower()
            if suffix in (".pdf", ".docx"):
                from app.services.manifest_extractor import ManifestExtractor, ManifestExtractionError
                try:
                    manifest_bytes = ManifestExtractor().extract(Path(str(manifest_path)))
                    manifest = ManifestLoader().load_from_bytes(manifest_bytes)
                except ManifestExtractionError as exc:
                    ErrorDialog.show_error(
                        self,
                        message="Could not extract manifest from report",
                        detail=str(exc),
                        recovery="Ensure the file was exported by Pramaan with an embedded manifest.",
                    )
                    return
            else:
                manifest = ManifestLoader().load(Path(manifest_path))
        except (validators.ValidationError, FolderHashError) as exc:
            # We use a user-friendly error from pre-validation if available
            if self._manifest_info.isVisible() and "Detected" in self._info_title.text():
                ErrorDialog.show_error(
                    self,
                    message="Invalid Manifest Type",
                    detail=self._info_text.text().replace("<br>", "\n").replace("<b>", "").replace("</b>", ""),
                    recovery="Please select a valid Pramaan Manifest.",
                )
            else:
                ErrorDialog.show_error(
                    self,
                    message="Cannot start the verification",
                    detail=str(exc),
                    recovery="Choose a valid manifest and target folder, then try again.",
                )
            return

        self._results_table.clear()
        self._progress_panel.setVisible(True)
        self._progress_panel.reset(total_files=0, total_bytes=0)
        self._set_running(True)

        try:
            self._session = self._service.start_verification(
                manifest=manifest,
                target_directory=str(folder),
                strict_verification=self._config.strict_verification,
                ignore_timestamps=self._config.ignore_timestamps,
                on_progress=self._on_progress,
                on_complete=self._on_complete,
                on_error=self._on_error,
            )
            self.verify_started.emit(str(folder))
        except Exception as exc:
            self._set_running(False)
            ErrorDialog.show_error(
                self,
                message="Failed to start verification worker",
                detail=str(exc),
            )

    def _on_cancel(self) -> None:
        if self._session and self._service.is_verifying():
            self._progress_panel.set_finished_label("Cancelling...")
            self._service.cancel_verification(self._session.session_id)

    def _on_progress(self, event: ProgressEvent) -> None:
        self.verify_progressed.emit(event)
        self._progress_panel.update_progress(event)
        if self._session:
            # We don't have a stream like the old ScanService right now, we have to pull from the session list.
            # But the results table expects single results appended, or a full batch.
            # DataTable doesn't know about VerificationSession, it needs to be updated.
            pass

    def _on_complete(self, session: VerificationSession) -> None:
        self._set_running(False)
        self._export_btn.setEnabled(True)
        
        # Populate results table
        if hasattr(session, "results") and session.results:
            self._results_table.set_results(session.results)
        else:
            self._results_table.clear()
        
        if session.status == VerificationSessionStatus.CANCELLED.value:
            self._progress_panel.set_finished_label("Verification cancelled")
        else:
            self._progress_panel.set_finished_label(f"Verification complete: {session.statistics.total_files} files")
        
        self._progress_panel.set_active(False)
            
        self.verify_completed.emit(session)

    def _on_error(self, message: str) -> None:
        self._set_running(False)
        self._progress_panel.set_finished_label("Verification failed")
        self._progress_panel.set_active(False)
        ErrorDialog.show_error(
            self,
            message="Verification Failed",
            detail=message,
        )

    def _set_running(self, running: bool) -> None:
        self._manifest_zone.setEnabled(not running)
        self._folder_zone.setEnabled(not running)
        self._start_btn.setEnabled(not running)
        self._export_btn.setEnabled(not running)
        self._start_btn.setText("  Verifying..." if running else "  Start Verification")

    def _on_text_copied(self, count: int) -> None:
        self.toast_requested.emit(f"Copied {count} row{'s' if count != 1 else ''} to clipboard.")

    def _on_details_requested(self, row_index: int) -> None:
        if not self._session or not hasattr(self._session, "results"):
            return
        # Display details dialog. To be implemented properly in Phase 6.
        pass
