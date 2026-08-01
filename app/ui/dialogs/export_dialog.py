"""Export Center dialog — professional export configuration UI.

A desktop-quality dialog for configuring and launching exports.  The dialog
collects user options into an :class:`~app.services.export_service.ExportRequest`
and delegates all generation to :class:`~app.services.export_service.ExportService`.

Sections:
    1. Export Source — what data to include
    2. Export Format — TXT / CSV / JSON / HTML
    3. Export Metadata — which information sections to include
    4. Destination — output folder and filename preview

Premium UI: ``QFrame[role="card"]`` sections, icon-decorated headers, accent
primary button, consistent typography roles.

v1.1.0 Milestone 4.1 Sprint 1:
- BUG-001 fix: deferred signal connections prevent signal-during-construction
  crash (``_format_group`` AttributeError).
- Export Source UX: styled containers with accent left-border on selection,
  accent background tint, smooth hover transitions.
- Export Format UX: explicit checked/hover/disabled states via inline QSS
  using theme tokens (no hardcoded colors).
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

from PySide6.QtCore import QDate, QSize, Qt, Signal, QThread
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from folderhash.utils import format_duration, format_size

try:
    from app.diagnostics.instrumentation import CheckpointTracker, QtEventTracker
except ImportError:
    class CheckpointTracker:
        def __init__(self, n): pass
        def __enter__(self): return self
        def __exit__(self, *a): pass
    class QtEventTracker(CheckpointTracker):
        pass
from app.models.duplicates import DuplicateAnalysis, DuplicateGroup
from app.models.scan_session import ScanSession
from app.services.export.contracts import (
    ExportFormat,
    ExportMetadata,
    ExportRequest,
    ExportResult,
    ExportSource,
)
from app.services.export.utils import generate_export_filename
from app.services.export.facade import ExportFacade
from app.services.export.models import CaseDetails
from app.ui.icons import make_icon, make_pixmap
from app.ui.themes.light import LIGHT_THEME
from app.ui.themes.theme_manager import current_theme
from app.services.session_cache_service import SessionCacheService
from app.models.export_session import ExportSession
from app.ui.dialogs.export_panels import (
    SelectedFilesPanel, 
    FilterPanel, 
    DuplicateGroupPanel,
    EntireScanPanel,
    DuplicateAnalysisPanel
)
from app.services.history_service import HistoryService


class StrictComboBox(QComboBox):
    """Combobox that ignores mouse wheel scrolling unless its popup is open."""
    def wheelEvent(self, event):
        event.ignore()



class StrictDateEdit(QDateEdit):
    """DateEdit that ignores mouse wheel scrolling to prevent accidental changes."""
    def wheelEvent(self, event):
        event.ignore()


logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Format card data
# ---------------------------------------------------------------------------

_FORMAT_INFO: dict[ExportFormat, dict[str, str]] = {
    ExportFormat.TXT: {
        "label": "TXT",
        "description": "Readable forensic summary",
        "icon": "file-text",
    },
    ExportFormat.CSV: {
        "label": "CSV",
        "description": "Professional spreadsheet",
        "icon": "file-text",
    },
    ExportFormat.JSON: {
        "label": "JSON",
        "description": "Structured machine data",
        "icon": "file-text",
    },
    ExportFormat.HTML: {
        "label": "HTML",
        "description": "Standalone forensic report",
        "icon": "file-text",
    },
    ExportFormat.MANIFEST: {
        "label": "MANIFEST",
        "description": "Verify Center manifest",
        "icon": "file-code",
    },
    ExportFormat.PDF: {
        "label": "PDF",
        "description": "Report with embedded manifest",
        "icon": "file-text",
    },
    ExportFormat.DOCX: {
        "label": "DOCX",
        "description": "Report with embedded manifest",
        "icon": "file-text",
    },
}



class ExportWorker(QThread):
    finished_exports = Signal(list)

    def __init__(self, service, requests: list[ExportRequest], parent=None):
        super().__init__(parent)
        self.service = service
        self.requests = requests
        
    def run(self):
        try:
            from app.diagnostics.instrumentation import DiagnosticTracker, log_event, set_state, set_session_id
            set_state("Exporting")
            if self.requests and getattr(self.requests[0].session, "session_id", None):
                set_session_id(self.requests[0].session.session_id)
        except ImportError:
            DiagnosticTracker = None
            log_event = None

        def _do_export():
            results = []
            for req in self.requests:
                if log_event:
                    log_event("EXPORT", "export_format_start", sub_stage=req.format.value)
                try:
                    res = self.service.export(req)
                    results.append(res)
                except Exception as e:
                    err_res = ExportResult(success=False, request=req, path=req.destination, message=f"Unexpected error: {str(e)}")
                    results.append(err_res)
                    if log_event:
                        log_event("EXPORT", "export_format_error", sub_stage=req.format.value, error=str(e))
                else:
                    if log_event:
                        log_event("EXPORT", "export_format_success", sub_stage=req.format.value)
            self.finished_exports.emit(results)

        if DiagnosticTracker:
            with DiagnosticTracker("EXPORT", "export_batch"):
                _do_export()
        else:
            _do_export()


class ExportDialog(QDialog):
    """Professional Export Center dialog.

    Signals:
        export_completed: Emitted when an export finishes successfully,
            carrying the :class:`ExportResult`.

    BUG-001 fix (v1.1.0 Milestone 4.1 Sprint 1):
        All signal connections are deferred until after all 4 UI sections are
        fully constructed.  This prevents the signal-during-construction crash
        where ``radio.setChecked(True)`` in ``_build_source_section()`` would
        fire ``_on_source_changed()`` → ``_selected_format()`` → access
        ``self._format_group`` before ``_build_format_section()`` created it.
    """

    export_completed = Signal(object)

    from enum import Enum
    class SelectorMode(Enum):
        STANDARD = "standard"
        ADVANCED = "advanced"
    def __init__(
        self,
        session=None,
        *,
        default_export_folder: str = "",
        naming_pattern: str = "",
        manifest_author: str = "",
        selected_results: list | None = None,
        selected_group: DuplicateGroup | None = None,
        filtered_results: list | None = None,
        initial_source: ExportSource | None = None,
        session_cache_service: SessionCacheService | None = None,
        history_service: HistoryService | None = None,
        selector_mode: SelectorMode = SelectorMode.STANDARD,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._selector_mode = selector_mode
        self._session_cache = session_cache_service
        self._history = history_service
        # SET-003: naming pattern / author come from settings and flow into the
        # filename generator and export request respectively.
        
        self._init_tracker = CheckpointTracker("ExportDialog_constructor")
        self._init_tracker.__enter__()
        
        self._naming_pattern = naming_pattern
        self._manifest_author = manifest_author
        self._service = ExportFacade()
        
        self._active_session = session
        from app.models.exportable_session import get_exportable_session
        if session is None:
            # We create a dummy session if none is provided. It will be replaced when a scan is selected.
            self._session = get_exportable_session(ScanSession(folder="No scan selected", algorithms=["SHA256"]))
        else:
            self._session = get_exportable_session(session)
            
        self._export_session = ExportSession(self._session)
        self._export_session.destination_folder = Path(default_export_folder) if default_export_folder else Path.home()
        if selected_results:
            self._export_session.selected_files = {
                str(getattr(r, "path", getattr(getattr(r, "record", None), "path", ""))) 
                for r in selected_results
            }
        if selected_group:
            self._export_session.selected_group_id = selected_group.digest

        # Pre-initialize attributes that signal handlers depend on.
        self._initial_source = initial_source
        self._source_combo: QComboBox | None = None
        self._source_stack: QStackedWidget | None = None
        # Case Details persist for the lifetime of this dialog session so the
        # form survives reopening / multi-format export without resetting.
        self._case_details: CaseDetails | None = None

        self.setWindowTitle("Advanced Export Center" if self._selector_mode == ExportDialog.SelectorMode.ADVANCED else "Export Center")
        self.setMinimumSize(620, 580)
        self.resize(680, 720)
        self.setWindowFlags(
            Qt.WindowType.Dialog
            | Qt.WindowType.WindowCloseButtonHint
            | Qt.WindowType.WindowTitleHint
        )

        with CheckpointTracker("Widget_creation"):
            self._build_ui()

        # ---- Deferred signal connections (BUG-001 fix) ----
        # Connect signals AFTER all sections are built so no handler can
        # access a widget that hasn't been created yet.
        # Connect signals AFTER all sections are built
        with CheckpointTracker("Signal_connections"):
            self._source_combo.currentIndexChanged.connect(self._on_source_changed)
            self._path_edit.textChanged.connect(self._on_destination_changed)
            if self._session_cache:
                self._scan_combo.currentIndexChanged.connect(self._on_scan_selection_changed)

        with CheckpointTracker("Synchronous_init"):
            self._update_summary_card()
            self._update_export_button()
            self._on_source_changed()
            self._on_format_changed()

        # Explicit accessibility tab order
        if self._selector_mode == ExportDialog.SelectorMode.STANDARD:
            QWidget.setTabOrder(self._source_combo, self._format_btn)
            QWidget.setTabOrder(self._format_btn, self._path_edit)
        else:
            btns = self._advanced_btn_group.buttons()
            if btns:
                QWidget.setTabOrder(self._source_combo, btns[0])
                for i in range(len(btns) - 1):
                    QWidget.setTabOrder(btns[i], btns[i+1])
                QWidget.setTabOrder(btns[-1], self._path_edit)
            else:
                QWidget.setTabOrder(self._source_combo, self._path_edit)

        QWidget.setTabOrder(self._path_edit, self._browse_btn)
        QWidget.setTabOrder(self._browse_btn, self._cancel_btn)
        QWidget.setTabOrder(self._cancel_btn, self._export_btn)
        
        self._init_tracker.__exit__(None, None, None)

    # -- UI construction ------------------------------------------------------

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        
        from app.ui.effects import apply_shadow
        apply_shadow(self)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        scroll.setWidget(content)
        root.addWidget(scroll, 1)

        t = current_theme()
        body = QVBoxLayout(content)
        body.setContentsMargins(t.spacing.content_margin, t.spacing.card_padding_v, t.spacing.content_margin, t.spacing.lg)
        body.setSpacing(t.spacing.section_gap)

        # Dialog title.
        header = QHBoxLayout()
        header.setSpacing(t.spacing.field_gap)
        icon = QLabel()
        icon.setPixmap(make_pixmap("download", tone="accent", size=t.sizing.icon_lg))
        header.addWidget(icon)
        title = QLabel("Export Center")
        title.setProperty("role", "h1")
        header.addWidget(title)
        header.addStretch()
        body.addLayout(header)

        # 0. Select Scan (Sprint 2).
        if self._session_cache:
            body.addWidget(self._build_scan_section())

        # 0.5 Summary Card (Milestone 4.2).
        body.addWidget(self._build_summary_section())

        # 1. Case Details (mandatory case metadata) — placed at the very top of
        #    the section stack, ahead of Export Source.
        body.addWidget(self._build_case_details_section())

        # 2. Export Source.
        body.addWidget(self._build_source_section(), 1)

        # 3. Export Format.
        body.addWidget(self._build_format_section())

        # 4. Destination.
        body.addWidget(self._build_destination_section())

        # 5. Metadata.
        self._metadata_section_widget = self._build_metadata_section()
        body.addWidget(self._metadata_section_widget)

        # Action buttons (outside scroll area).
        actions = QHBoxLayout()
        actions.setContentsMargins(t.spacing.content_margin, t.spacing.sm, t.spacing.content_margin, t.spacing.card_padding_v)
        actions.setSpacing(t.spacing.field_gap)

        actions.addStretch()

        self._export_btn = QPushButton("  Export")
        self._export_btn.setProperty("variant", "primary")
        self._export_btn.setIcon(make_icon("download", tone="on_accent", size=t.sizing.icon_md))
        self._export_btn.setIconSize(QSize(t.sizing.icon_md, t.sizing.icon_md))
        self._export_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._export_btn.clicked.connect(self._on_export)
        actions.addWidget(self._export_btn)

        self._cancel_btn = QPushButton("Cancel")
        self._cancel_btn.setProperty("variant", "ghost")
        self._cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._cancel_btn.clicked.connect(self.reject)
        actions.addWidget(self._cancel_btn)

        root.addLayout(actions)

    # -- Section: Scan Dropdown (v1.1.0 M4.1 Sprint 2) ------------------------

    def _build_scan_section(self) -> QFrame:
        t = current_theme()
        card = QFrame()
        card.setProperty("role", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(t.spacing.card_padding_h, t.spacing.card_padding_v, t.spacing.card_padding_h, t.spacing.card_padding_v)
        layout.setSpacing(t.spacing.field_gap)

        header = QHBoxLayout()
        header.setSpacing(t.spacing.sm)
        icon = QLabel()
        icon.setPixmap(make_pixmap("clock", tone="accent", size=t.sizing.icon_md))
        header.addWidget(icon)
        title = QLabel("Select Scan")
        title.setProperty("role", "h3")
        header.addWidget(title)
        header.addStretch()
        layout.addLayout(header)

        sep = QFrame()
        sep.setProperty("role", "separator")
        sep.setFixedHeight(1)
        layout.addWidget(sep)

        self._scan_combo = StrictComboBox()
        self._scan_combo.setMinimumHeight(t.sizing.input_height)
        self._populate_scan_combo()
        layout.addWidget(self._scan_combo)

        return card

    def _populate_scan_combo(self) -> None:
        self._scan_combo.clear()
        from app.models.exportable_session import get_exportable_session

        # If there's a valid active session, add it
        if self._active_session:
            active_ext = get_exportable_session(self._active_session)
            if active_ext.folder != "No scan selected":
                active_label = self._format_session_label(active_ext, prefix="[Active] ")
                self._scan_combo.addItem(active_label, self._active_session)

        if self._session_cache:
            for session in self._session_cache.list_sessions():
                if self._active_session and session.session_id == self._active_session.session_id:
                    continue
                
                ext = get_exportable_session(session)
                label = self._format_session_label(ext)
                self._scan_combo.addItem(label, session)
                    
        # Select first available if we don't have an active one
        if self._active_session is None and self._scan_combo.count() > 0:
            self._scan_combo.setCurrentIndex(0)

    def _format_session_label(self, session, prefix: str = "") -> str:
        folder_name = Path(session.folder).name if session.folder else "Unknown"
        algos = ", ".join(session.algorithms) if session.algorithms else "Manifest"
        files = session.total_files
        return f"{prefix}{folder_name} ({algos}) — {files:,} files"

    # -- Section: Case Details (mandatory case metadata) ----------------------

    def _build_case_details_section(self) -> QFrame:
        """Build the Case Details card collecting mandatory case metadata.

        Fields: FIR/TIP identifier type (chips), Identifier Number, Date
        (calendar popup), Section, Police Station, Investigating Officer.

        The card lives at the top of the section stack and gates the Export
        button: every field must be non-empty (whitespace trimmed) and an
        identifier type must be selected before export is permitted.  Field
        state is bound to this dialog instance so it survives reopening the
        dialog / exporting multiple formats within the same session.
        """
        t = current_theme()
        card = QFrame()
        card.setProperty("role", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(t.spacing.card_padding_h, t.spacing.card_padding_v, t.spacing.card_padding_h, t.spacing.card_padding_v)
        layout.setSpacing(t.spacing.md)

        header = QHBoxLayout()
        header.setSpacing(t.spacing.sm)
        icon = QLabel()
        icon.setPixmap(make_pixmap("info", tone="accent", size=t.sizing.icon_md))
        header.addWidget(icon)
        title = QLabel("Case Details")
        title.setProperty("role", "h3")
        header.addWidget(title)
        header.addStretch()
        layout.addLayout(header)

        sep = QFrame()
        sep.setProperty("role", "separator")
        sep.setFixedHeight(1)
        layout.addWidget(sep)

        form = QGridLayout()
        form.setHorizontalSpacing(t.spacing.md)
        form.setVerticalSpacing(t.spacing.field_gap)
        form.setContentsMargins(0, t.spacing.xs, 0, 0)
        form.setColumnStretch(1, 1)

        def _field_label(text: str) -> QLabel:
            lbl = QLabel(text)
            lbl.setProperty("role", "muted")
            return lbl

        # Row 0 — Identifier Type (FIR / TIP chip buttons).
        # Uses the existing "algo-chip" design token (Single Source of Truth);
        # QButtonGroup enforces exclusivity across the checkable push buttons.
        self._case_type_group = QButtonGroup(self)
        type_row = QHBoxLayout()
        type_row.setSpacing(t.spacing.sm)
        self._case_fir_radio = QPushButton("FIR")
        self._case_tip_radio = QPushButton("TIP")
        for _chip in (self._case_fir_radio, self._case_tip_radio):
            _chip.setCheckable(True)
            _chip.setProperty("role", "algo-chip")
            _chip.setCursor(Qt.CursorShape.PointingHandCursor)
        self._case_type_group.addButton(self._case_fir_radio)
        self._case_type_group.addButton(self._case_tip_radio)
        type_row.addWidget(self._case_fir_radio)
        type_row.addWidget(self._case_tip_radio)
        type_row.addStretch()
        form.addWidget(_field_label("Type"), 0, 0)
        form.addLayout(type_row, 0, 1)

        # Row 1 — Identifier Number (single line edit for both FIR / TIP).
        self._case_identifier_edit = QLineEdit()
        self._case_identifier_edit.setMinimumHeight(34)
        self._case_identifier_edit.setPlaceholderText("Identifier number")
        form.addWidget(_field_label("Identifier Number"), 1, 0)
        form.addWidget(self._case_identifier_edit, 1, 1)

        # Row 2 — Date (PremiumDatePicker with custom calendar popup).
        from app.ui.widgets.premium_date_picker import PremiumDatePicker
        self._case_date_edit = PremiumDatePicker()
        self._case_date_edit.setMinimumHeight(34)
        self._case_date_edit.setDisplayFormat("dd MMMM yyyy")
        self._case_date_edit.setMaximumDate(QDate.currentDate())
        self._case_date_edit.setDate(QDate.currentDate())
        form.addWidget(_field_label("Date"), 2, 0)
        form.addWidget(self._case_date_edit, 2, 1)

        # Row 3 — Section.
        self._case_section_edit = QLineEdit()
        self._case_section_edit.setMinimumHeight(34)
        self._case_section_edit.setPlaceholderText("Section")
        form.addWidget(_field_label("Section"), 3, 0)
        form.addWidget(self._case_section_edit, 3, 1)

        # Row 4 — Police Station.
        self._case_station_edit = QLineEdit()
        self._case_station_edit.setMinimumHeight(34)
        self._case_station_edit.setPlaceholderText("Police station")
        form.addWidget(_field_label("Police Station"), 4, 0)
        form.addWidget(self._case_station_edit, 4, 1)

        # Row 5 — Investigating Officer.
        self._case_officer_edit = QLineEdit()
        self._case_officer_edit.setMinimumHeight(34)
        self._case_officer_edit.setPlaceholderText("Investigating officer name")
        form.addWidget(_field_label("Investigating Officer"), 5, 0)
        form.addWidget(self._case_officer_edit, 5, 1)

        layout.addLayout(form)

        # Restore any previously entered values (session persistence across
        # dialog reopen / multi-format export).
        self._restore_case_details()

        # Real-time validation — refresh the export button as the user edits.
        self._case_fir_radio.toggled.connect(self._on_case_details_changed)
        self._case_tip_radio.toggled.connect(self._on_case_details_changed)
        self._case_identifier_edit.textChanged.connect(self._on_case_details_changed)
        self._case_date_edit.dateChanged.connect(self._on_case_details_changed)
        self._case_section_edit.textChanged.connect(self._on_case_details_changed)
        self._case_station_edit.textChanged.connect(self._on_case_details_changed)
        self._case_officer_edit.textChanged.connect(self._on_case_details_changed)

        return card

    def _restore_case_details(self) -> None:
        """Repopulate the Case Details widgets from the persisted object."""
        stored = getattr(self, "_case_details", None)
        if stored is None:
            # Default selection: FIR (a type must always be chosen).
            self._case_fir_radio.setChecked(True)
            return

        if stored.identifier_type == "TIP":
            self._case_tip_radio.setChecked(True)
        else:
            self._case_fir_radio.setChecked(True)
        self._case_identifier_edit.setText(stored.identifier_value)
        self._case_section_edit.setText(stored.section)
        self._case_station_edit.setText(stored.police_station)
        self._case_officer_edit.setText(stored.investigating_officer)
        if stored.date:
            parsed = QDate.fromString(stored.date, "dd MMMM yyyy")
            if not parsed.isValid():
                # Fallback for legacy cached sessions stored as dd-MM-yyyy.
                parsed = QDate.fromString(stored.date, "dd-MM-yyyy")
            if parsed.isValid():
                # Clamp future dates to today (if loaded from a buggy old session).
                if parsed > QDate.currentDate():
                    parsed = QDate.currentDate()
                self._case_date_edit.setDate(parsed)

    def _selected_identifier_type(self) -> str | None:
        """Return the selected identifier type ("FIR"/"TIP") or None."""
        if getattr(self, "_case_fir_radio", None) and self._case_fir_radio.isChecked():
            return "FIR"
        if getattr(self, "_case_tip_radio", None) and self._case_tip_radio.isChecked():
            return "TIP"
        return None

    def _case_details_valid(self) -> bool:
        """True only when every mandatory Case Details field is valid."""
        if not hasattr(self, "_case_identifier_edit"):
            return False
        if self._selected_identifier_type() is None:
            return False
        for edit in (
            self._case_identifier_edit,
            self._case_section_edit,
            self._case_station_edit,
            self._case_officer_edit,
        ):
            if not edit.text().strip():
                return False
        return True

    def _build_case_details(self) -> CaseDetails:
        """Construct the single-source-of-truth CaseDetails object."""
        return CaseDetails(
            identifier_type=self._selected_identifier_type() or "",
            identifier_value=self._case_identifier_edit.text().strip(),
            date=self._case_date_edit.date().toString("dd MMMM yyyy"),
            section=self._case_section_edit.text().strip(),
            police_station=self._case_station_edit.text().strip(),
            investigating_officer=self._case_officer_edit.text().strip(),
        )

    def _on_case_details_changed(self, *args) -> None:
        """Persist the current Case Details and refresh export readiness."""
        self._case_details = self._build_case_details()
        self._update_export_button()

    # -- Section: Source (v1.1.0 M4.1 UX) ------------------------------------

    def _build_source_section(self) -> QFrame:
        t = current_theme()
        card = QFrame()
        card.setProperty("role", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(t.spacing.card_padding_h, t.spacing.card_padding_v, t.spacing.card_padding_h, t.spacing.card_padding_v)
        layout.setSpacing(t.spacing.md)

        header = QHBoxLayout()
        header.setSpacing(t.spacing.sm)
        icon = QLabel()
        icon.setPixmap(make_pixmap("database", tone="accent", size=t.sizing.icon_md))
        header.addWidget(icon)
        title = QLabel("Export Source")
        title.setProperty("role", "h3")
        header.addWidget(title)
        header.addStretch()
        layout.addLayout(header)

        sep = QFrame()
        sep.setProperty("role", "separator")
        sep.setFixedHeight(1)
        layout.addWidget(sep)

        self._source_combo = StrictComboBox()
        self._source_combo.setMinimumHeight(t.sizing.input_height)
        layout.addWidget(self._source_combo)

        # Stacked widget for contextual panels
        self._source_stack = QStackedWidget()
        
        with CheckpointTracker("Layout_creation_and_Tables"):
            # Entire Scan panel
            self._entire_scan_panel = EntireScanPanel(self._export_session)
            self._source_stack.addWidget(self._entire_scan_panel)
            
            # Duplicate Analysis panel
            self._duplicate_analysis_panel = DuplicateAnalysisPanel(self._export_session)
            self._source_stack.addWidget(self._duplicate_analysis_panel)
            
            # Selected files panel
            self._sel_files_panel = SelectedFilesPanel(self._export_session)
            self._sel_files_panel.selection_changed.connect(self._update_summary_card)
            self._source_stack.addWidget(self._sel_files_panel)
            
            # Filter panel
            self._filter_panel = FilterPanel(self._export_session)
            self._filter_panel.filter_changed.connect(self._update_summary_card)
            self._source_stack.addWidget(self._filter_panel)
            
            # Duplicate group panel
            self._group_panel = DuplicateGroupPanel(self._export_session)
            self._group_panel.group_selected.connect(self._update_summary_card)
            self._source_stack.addWidget(self._group_panel)
        
        layout.addWidget(self._source_stack)
        self._source_stack.hide()

        self._populate_source_combo()
        return card

    def _populate_source_combo(self) -> None:
        self._source_combo.blockSignals(True)
        self._source_combo.clear()
        
        is_active = (self._active_session is not None and self._session.session_id == self._active_session.session_id)
        
        has_duplicates = (
            self._session.duplicate_analysis is not None 
            and not self._session.duplicate_analysis.is_empty()
        )
        
        sources = [
            (ExportSource.ENTIRE_SCAN, "Entire Scan"),
        ]
        
        if has_duplicates:
            sources.append((ExportSource.DUPLICATE_ANALYSIS, "Duplicate Analysis"))
            
        if is_active:
            sources.append((ExportSource.SELECTED_FILES, "Selected Files"))
            if has_duplicates:
                sources.append((ExportSource.SELECTED_DUPLICATE_GROUP, "Selected Duplicate Group"))
            sources.append((ExportSource.FILTERED_RESULTS, "Current Filtered Results"))
        
        for source, label in sources:
            self._source_combo.addItem(label, source)
            
        # Smart defaults
        default_index = 0
        if self._initial_source is not None:
            default_index = self._source_combo.findData(self._initial_source)
            
        if default_index >= 0:
            self._source_combo.setCurrentIndex(default_index)
            
        self._source_combo.blockSignals(False)

    # -- Format configurations (v1.1.0 Sprint 2) ------------------------------------

    def _build_format_section(self) -> QFrame:
        t = current_theme()
        card = QFrame()
        card.setProperty("role", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(t.spacing.card_padding_h, t.spacing.card_padding_v, t.spacing.card_padding_h, t.spacing.card_padding_v)
        layout.setSpacing(t.spacing.field_gap)

        header = QHBoxLayout()
        header.setSpacing(t.spacing.sm)
        icon = QLabel()
        icon.setPixmap(make_pixmap("file-text", tone="accent", size=t.sizing.icon_md))
        header.addWidget(icon)
        title = QLabel("Export Format")
        title.setProperty("role", "h3")
        header.addWidget(title)
        header.addStretch()
        layout.addLayout(header)

        sep = QFrame()
        sep.setProperty("role", "separator")
        sep.setFixedHeight(1)
        layout.addWidget(sep)

        self._selected_fmt = ExportFormat.JSON if self._selector_mode == ExportDialog.SelectorMode.ADVANCED else ExportFormat.PDF

        def set_format(fmt: ExportFormat) -> None:
            self._selected_fmt = fmt
            if self._selector_mode == ExportDialog.SelectorMode.STANDARD:
                label = _FORMAT_INFO[fmt]["label"]
                self._format_btn.setText(f"{label} Report" if fmt in (ExportFormat.PDF, ExportFormat.DOCX) else label)
            self._on_format_changed()

        if self._selector_mode == ExportDialog.SelectorMode.STANDARD:
            self._format_btn = QPushButton("PDF Report")
            self._format_btn.setMinimumHeight(t.sizing.input_height)
            self._format_btn.setProperty("role", "format-option")
            self._format_btn.setAccessibleName("Export format selector")
            
            from PySide6.QtWidgets import QMenu
            menu = QMenu(self)
            
            PRIMARY_EXPORT_FORMATS = [ExportFormat.PDF, ExportFormat.DOCX]
            ADVANCED_EXPORT_FORMATS = [ExportFormat.JSON, ExportFormat.CSV, ExportFormat.HTML, ExportFormat.TXT, ExportFormat.MANIFEST]

            for fmt in PRIMARY_EXPORT_FORMATS:
                action = menu.addAction(f"{_FORMAT_INFO[fmt]['label']} Report")
                action.triggered.connect(lambda checked=False, f=fmt: set_format(f))
                
            menu.addSeparator()
            adv_menu = menu.addMenu("Advanced Formats")
            
            for fmt in ADVANCED_EXPORT_FORMATS:
                lbl = "Manifest (JSON)" if fmt == ExportFormat.MANIFEST else _FORMAT_INFO[fmt]['label']
                action = adv_menu.addAction(lbl)
                action.triggered.connect(lambda checked=False, f=fmt: set_format(f))
                
            self._format_btn.setMenu(menu)
            layout.addWidget(self._format_btn)
        else:
            # Advanced Mode Grid Layout
            # Create a radio button group
            from PySide6.QtWidgets import QRadioButton, QGroupBox
            self._advanced_btn_group = QButtonGroup(self)
            grid = QGridLayout()
            grid.setSpacing(t.spacing.md)
            
            # Raw Data Box
            raw_box = QGroupBox("Raw Data")
            raw_layout = QVBoxLayout(raw_box)
            for fmt in [ExportFormat.JSON, ExportFormat.HTML, ExportFormat.TXT]:
                rb = QRadioButton(_FORMAT_INFO[fmt]['label'])
                rb.toggled.connect(lambda checked, f=fmt: set_format(f) if checked else None)
                if fmt == ExportFormat.JSON:
                    rb.setChecked(True)
                self._advanced_btn_group.addButton(rb)
                raw_layout.addWidget(rb)
            grid.addWidget(raw_box, 0, 0)
            
            # Evidence Box
            evidence_box = QGroupBox("Evidence")
            evidence_layout = QVBoxLayout(evidence_box)
            rb_manifest = QRadioButton("Embedded Manifest")
            rb_manifest.toggled.connect(lambda checked, f=ExportFormat.MANIFEST: set_format(f) if checked else None)
            self._advanced_btn_group.addButton(rb_manifest)
            evidence_layout.addWidget(rb_manifest)
            evidence_layout.addStretch()
            grid.addWidget(evidence_box, 0, 1)
            
            # Coming Soon Box (Disabled)
            coming_soon_box = QGroupBox("Coming Soon")
            coming_soon_box.setEnabled(False)
            cs_layout = QVBoxLayout(coming_soon_box)
            for name in ["XML", "SQLite", "Excel", "Evidence Package"]:
                cs_layout.addWidget(QRadioButton(name))
            grid.addWidget(coming_soon_box, 1, 0, 1, 2)
            
            layout.addLayout(grid)

        return card

    # -- Section: Metadata ----------------------------------------------------

    def _build_metadata_section(self) -> QFrame:
        t = current_theme()
        card = QFrame()
        card.setProperty("role", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(t.spacing.card_padding_h, t.spacing.card_padding_v, t.spacing.card_padding_h, t.spacing.card_padding_v)
        layout.setSpacing(t.spacing.field_gap)

        header = QHBoxLayout()
        header.setSpacing(t.spacing.sm)
        icon = QLabel()
        icon.setPixmap(make_pixmap("info", tone="accent", size=t.sizing.icon_md))
        header.addWidget(icon)
        title = QLabel("Export Metadata")
        title.setProperty("role", "h3")
        header.addWidget(title)
        header.addStretch()
        layout.addLayout(header)

        sep = QFrame()
        sep.setProperty("role", "separator")
        sep.setFixedHeight(1)
        layout.addWidget(sep)

        grid = QGridLayout()
        grid.setSpacing(t.spacing.inline_gap)
        grid.setContentsMargins(0, t.spacing.xs, 0, 0)

        self._meta_checks: dict[str, QCheckBox] = {}
        checkboxes = [
            ("scan_info", "Scan Information", "Includes system information, paths, and run parameters"),
            ("algorithms", "Algorithms Used", "Includes the hashing algorithms selected for this scan"),
            ("timestamps", "Timestamps", "Includes scan start, completion, and duration times"),
            ("duplicate_summary", "Duplicate Summary", "Includes duplicate group counts and wasted space metrics"),
            ("file_sizes", "File Sizes", "Includes individual file sizes in bytes"),
            ("relative_paths", "Relative Paths", "Includes paths relative to the scan root folder"),
            ("absolute_paths", "Absolute Paths", "Includes full absolute file paths on disk"),
            ("errors", "Errors", "Includes permission errors and unreadable file alerts"),
            ("warnings", "Warnings", "Includes soft warnings and skipped file notices"),
        ]

        for idx, (key, label, desc) in enumerate(checkboxes):
            cb = QCheckBox(label)
            cb.setChecked(True)
            cb.setAccessibleDescription(desc)
            self._meta_checks[key] = cb
            row = idx // 3
            col = idx % 3
            grid.addWidget(cb, row, col)

        layout.addLayout(grid)

        return card

    # -- Section: Destination -------------------------------------------------

    def _build_destination_section(self) -> QFrame:
        t = current_theme()
        card = QFrame()
        card.setProperty("role", "card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(t.spacing.card_padding_h, t.spacing.card_padding_v, t.spacing.card_padding_h, t.spacing.card_padding_v)
        layout.setSpacing(t.spacing.field_gap)

        header = QHBoxLayout()
        header.setSpacing(t.spacing.sm)
        icon = QLabel()
        icon.setPixmap(make_pixmap("folder", tone="accent", size=t.sizing.icon_md))
        header.addWidget(icon)
        title = QLabel("Destination")
        title.setProperty("role", "h3")
        header.addWidget(title)
        header.addStretch()
        layout.addLayout(header)

        sep = QFrame()
        sep.setProperty("role", "separator")
        sep.setFixedHeight(1)
        layout.addWidget(sep)

        # Folder row.
        folder_row = QHBoxLayout()
        folder_row.setSpacing(t.spacing.sm)
        folder_label = QLabel("Save As")
        folder_label.setProperty("role", "muted")
        folder_label.setFixedWidth(50)
        folder_row.addWidget(folder_label)

        self._path_edit = QLineEdit()
        initial_dir = str(self._export_session.destination_folder) or str(Path.home() / "Documents")
        source = self._selected_source()
        fmt = self._selected_format()
        if source is not None and fmt is not None:
            self._path_edit.setText(str(Path(initial_dir) / generate_export_filename(self._session, fmt, source, self._naming_pattern)))
        else:
            self._path_edit.setText(initial_dir)
        # Do NOT connect textChanged here (BUG-001 fix) — deferred.
        folder_row.addWidget(self._path_edit, 1)

        self._browse_btn = QPushButton("  Browse")
        self._browse_btn.setIcon(make_icon("folder-open", tone="primary", size=t.sizing.icon_sm))
        self._browse_btn.setIconSize(QSize(t.sizing.icon_sm, t.sizing.icon_sm))
        self._browse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._browse_btn.clicked.connect(self._on_browse)
        folder_row.addWidget(self._browse_btn)

        layout.addLayout(folder_row)

        return card

    # -- Section: Summary (v1.1.0 M4.2 UX) ------------------------------------

    def _build_summary_section(self) -> QFrame:
        t = current_theme()
        self._summary_card = QFrame()
        self._summary_card.setProperty("role", "summary-card")
        layout = QVBoxLayout(self._summary_card)
        layout.setContentsMargins(t.spacing.card_padding_h, t.spacing.card_padding_v, t.spacing.card_padding_h, t.spacing.card_padding_v)
        layout.setSpacing(t.spacing.field_gap)

        header = QHBoxLayout()
        header.setSpacing(t.spacing.sm)
        icon = QLabel()
        icon.setPixmap(make_pixmap("info", tone="accent", size=t.sizing.icon_md))
        header.addWidget(icon)
        title = QLabel("Current Export Selection")
        title.setProperty("role", "h3")
        header.addWidget(title)
        header.addStretch()
        layout.addLayout(header)

        sep = QFrame()
        sep.setProperty("role", "separator")
        sep.setFixedHeight(1)
        layout.addWidget(sep)

        self._summary_grid = QGridLayout()
        self._summary_grid.setSpacing(t.spacing.section_gap)
        self._summary_grid.setContentsMargins(0, t.spacing.xs, 0, 0)
        
        self._summary_labels: dict[str, QLabel] = {}
        self._summary_wrappers: dict[str, QWidget] = {}
        
        metrics = [
            ("folder", "Scan", "folder"),
            ("time", "Scan Time", "calendar"),
            ("files", "Files", "file"),
            ("duplicates", "Duplicate Groups", "copy"),
            ("algorithms", "Algorithm", "cpu"),
            ("duration", "Duration", "clock"),
            ("size", "Estimated Export Size", "database"),
        ]
        
        for idx, (key, label_text, icon_name) in enumerate(metrics):
            item_layout = QVBoxLayout()
            item_layout.setSpacing(t.spacing.xs)
            item_layout.setContentsMargins(0, 0, 0, 0)
            
            title_row = QHBoxLayout()
            title_row.setSpacing(t.spacing.inline_gap)
            i_lbl = QLabel()
            i_lbl.setPixmap(make_pixmap(icon_name, tone="muted", size=t.sizing.icon_sm))
            title_row.addWidget(i_lbl)
            
            lbl = QLabel(label_text.upper())
            lbl.setProperty("role", "caption")
            title_row.addWidget(lbl)
            title_row.addStretch()
            item_layout.addLayout(title_row)
            
            val_lbl = QLabel("-")
            val_lbl.setProperty("role", "bodyStrong")
            val_lbl.setContentsMargins(t.sizing.icon_sm + t.spacing.inline_gap, 0, 0, 0)
            if key == "size":
                font = val_lbl.font()
                font.setBold(True)
                val_lbl.setFont(font)
            
            self._summary_labels[key] = val_lbl
            item_layout.addWidget(val_lbl)
            
            wrapper = QWidget()
            wrapper.setLayout(item_layout)
            self._summary_wrappers[key] = wrapper
            
            row = idx // 2
            col = idx % 2
            self._summary_grid.addWidget(wrapper, row, col)
            
        layout.addLayout(self._summary_grid)
        return self._summary_card

    def _update_summary_card(self) -> None:
        """Update the summary card metrics based on current session and source."""
        if not hasattr(self, "_summary_labels"):
            return
            
        session = self._session
        
        # Calculate file count based on current source
        results = self._export_session.get_results_for_preview()
        file_count = len(results)
        
        folder_path = Path(session.folder)
        self._summary_labels["folder"].setText(folder_path.name or str(folder_path))
        
        if session.summary:
            try:
                from app.utils import time_utils
                scan_time = time_utils.format_display_datetime(session.started_at)
            except Exception:
                scan_time = session.started_at or "Unknown"
            duration = format_duration(session.summary.elapsed_seconds)
        else:
            scan_time = "Unknown"
            duration = "-"
            
        self._summary_labels["time"].setText(scan_time)
        self._summary_labels["duration"].setText(duration)
        self._summary_labels["files"].setText(f"{file_count:,}")
        
        if session.duplicate_analysis and not session.duplicate_analysis.is_empty():
            self._summary_wrappers["duplicates"].setVisible(True)
            self._summary_labels["duplicates"].setText(f"{session.duplicate_analysis.duplicate_group_count:,}")
        else:
            self._summary_wrappers["duplicates"].setVisible(False)
            
        algs = ", ".join(session.algorithms)
        self._summary_labels["algorithms"].setText(algs)
        
        formats = self._selected_formats()
        format_count = len(formats) if formats else 1
        est_bytes = file_count * 250 * format_count
        self._summary_labels["size"].setText(f"~{format_size(est_bytes)}")

    # -- Event handlers -------------------------------------------------------

    def _on_source_changed(self) -> None:
        source = self._selected_source()
        if source:
            self._export_session.active_source = source
            
            # Switch the stacked widget based on the selected source
            if source == ExportSource.ENTIRE_SCAN:
                self._source_stack.setCurrentWidget(self._entire_scan_panel)
                self._source_stack.show()
            elif source == ExportSource.DUPLICATE_ANALYSIS:
                self._source_stack.setCurrentWidget(self._duplicate_analysis_panel)
                self._source_stack.show()
            elif source == ExportSource.SELECTED_FILES:
                self._source_stack.setCurrentWidget(self._sel_files_panel)
                self._source_stack.show()
            elif source == ExportSource.FILTERED_RESULTS:
                self._source_stack.setCurrentWidget(self._filter_panel)
                self._source_stack.show()
            elif source == ExportSource.SELECTED_DUPLICATE_GROUP:
                self._source_stack.setCurrentWidget(self._group_panel)
                self._source_stack.show()
            else:
                self._source_stack.hide()
                
        self._update_summary_card()
        self._update_export_button()
        
        # Adjust table height for newly visible panel
        from app.ui.dialogs.export_panels import ResponsiveTableView
        if hasattr(self, "_source_stack") and self._source_stack.currentWidget():
            for table in self._source_stack.currentWidget().findChildren(ResponsiveTableView):
                table.adjust_height()

    def _on_format_changed(self) -> None:
        self._update_destination_extension()
        self._update_summary_card()
        self._update_export_button()

        if hasattr(self, "_metadata_section_widget"):
            fmt = self._selected_format()
            if fmt in (ExportFormat.PDF, ExportFormat.DOCX):
                self._metadata_section_widget.setVisible(False)
            else:
                self._metadata_section_widget.setVisible(True)

    def _update_destination_extension(self) -> None:
        """Keep the Save As path's extension in sync with the selected format."""
        if not hasattr(self, "_path_edit"):
            return  # Destination section not yet constructed.
        fmt = self._selected_format()
        if fmt is None:
            return
        current = self._path_edit.text().strip()
        if not current:
            return
            
        from app.core.export_metadata import get_metadata
        from app.core.export_path import update_export_extension
        
        metadata = get_metadata(fmt)
        updated = update_export_extension(current, metadata)
        
        if updated != current:
            self._path_edit.setText(updated)

    def _on_destination_changed(self) -> None:
        self._update_summary_card()
        self._update_export_button()

    def _on_browse(self) -> None:
        from app.core.export_metadata import get_metadata
        from app.core.export_path import normalize_export_path
        from app.platform.file_dialogs import save_file

        fmt = self._selected_format()
        metadata = get_metadata(fmt) if fmt else None

        raw_path = save_file(
            parent=self.window(),
            title="Save Export As",
            initial_dir=self._path_edit.text(),
            metadata=metadata,
        )

        if raw_path:
            if metadata:
                normalized = normalize_export_path(raw_path, metadata)
            else:
                normalized = raw_path
            self._path_edit.setText(normalized)



    def _on_scan_selection_changed(self, index: int) -> None:
        if index < 0:
            return
        session = self._scan_combo.itemData(index)
        if not session:
            return

        from app.models.exportable_session import get_exportable_session
        self._session = get_exportable_session(session)
        self._export_session.scan_session = self._session

        # Refresh all panels with new session
        self._entire_scan_panel.update_session(self._export_session)
        self._duplicate_analysis_panel.update_session(self._export_session)
        self._sel_files_panel.update_session(self._export_session)
        self._filter_panel.update_session(self._export_session)
        self._group_panel.update_session(self._export_session)

        # Re-populate the source dropdown
        self._populate_source_combo()

        # Update filename preview & export button
        self._update_summary_card()
        self._update_export_button()

    def _update_export_button(self) -> None:
        """Enable/disable the export button based on readiness."""
        if not hasattr(self, "_export_btn"):
            return  # Not yet constructed.
        path_text = self._path_edit.text().strip()
        has_path = bool(path_text) and Path(path_text).parent.is_dir() if path_text else False
        has_format = len(self._selected_formats()) > 0
        has_source = self._selected_source() is not None
        has_case_details = self._case_details_valid()
        self._export_btn.setEnabled(has_path and has_format and has_source and has_case_details)

    def resizeEvent(self, event) -> None:
        with QtEventTracker("ExportDialog_resizeEvent"):
            super().resizeEvent(event)
            from app.ui.dialogs.export_panels import ResponsiveTableView
            if hasattr(self, "_source_stack") and self._source_stack and self._source_stack.currentWidget():
                for table in self._source_stack.currentWidget().findChildren(ResponsiveTableView):
                    table.adjust_height()

    def showEvent(self, event) -> None:
        with QtEventTracker("ExportDialog_showEvent"):
            super().showEvent(event)

    def paintEvent(self, event) -> None:
        with QtEventTracker("ExportDialog_paintEvent"):
            super().paintEvent(event)

    def event(self, event) -> bool:
        with QtEventTracker(f"ExportDialog_event_{event.type().name}"):
            return super().event(event)

    def eventFilter(self, obj, event) -> bool:
        with QtEventTracker(f"ExportDialog_eventFilter_{event.type().name}"):
            return super().eventFilter(obj, event)

    def timerEvent(self, event) -> None:
        with QtEventTracker("ExportDialog_timerEvent"):
            super().timerEvent(event)

    def closeEvent(self, event) -> None:
        if hasattr(self, "_worker") and self._worker and self._worker.isRunning():
            event.ignore()
            return
        super().closeEvent(event)
        
    def reject(self) -> None:
        if hasattr(self, "_worker") and self._worker and self._worker.isRunning():
            return
        super().reject()

    # -- Selection helpers ----------------------------------------------------

    def _selected_source(self) -> ExportSource | None:
        idx = self._source_combo.currentIndex()
        if idx >= 0:
            return self._source_combo.itemData(idx)
        return None

    def _selected_formats(self) -> list[ExportFormat]:
        return [self._selected_fmt] if hasattr(self, "_selected_fmt") else []

    def _selected_format(self) -> ExportFormat | None:
        return self._selected_fmt if hasattr(self, "_selected_fmt") else None

    def _build_metadata(self) -> ExportMetadata:
        return ExportMetadata(
            scan_info=self._meta_checks["scan_info"].isChecked(),
            algorithms=self._meta_checks["algorithms"].isChecked(),
            timestamps=self._meta_checks["timestamps"].isChecked(),
            duplicate_summary=self._meta_checks["duplicate_summary"].isChecked(),
            file_sizes=self._meta_checks["file_sizes"].isChecked(),
            relative_paths=self._meta_checks["relative_paths"].isChecked(),
            absolute_paths=self._meta_checks["absolute_paths"].isChecked(),
            errors=self._meta_checks["errors"].isChecked(),
            warnings=self._meta_checks["warnings"].isChecked(),
        )

    # -- Export execution -----------------------------------------------------

    def _set_exporting_state(self, exporting: bool):
        self._export_btn.setEnabled(not exporting)
        self._cancel_btn.setEnabled(not exporting)
        self._source_combo.setEnabled(not exporting)
        self._path_edit.setEnabled(not exporting)
        self._browse_btn.setEnabled(not exporting)
        
        if hasattr(self, "_format_btn"):
            self._format_btn.setEnabled(not exporting)
        if hasattr(self, "_advanced_btn_group"):
            for btn in self._advanced_btn_group.buttons():
                btn.setEnabled(not exporting)
                
        if hasattr(self, "_meta_checks"):
            for cb in self._meta_checks.values():
                cb.setEnabled(not exporting)
            
        if hasattr(self, "_scan_combo"):
            self._scan_combo.setEnabled(not exporting)
            
        if exporting:
            self._export_btn.setText("  Exporting...")
        else:
            self._export_btn.setText("  Export")

    def _on_export_finished(self, results: list) -> None:
        if hasattr(self, "_worker") and self._worker:
            self._worker.deleteLater()
            self._worker = None
            
        self._set_exporting_state(False)
        
        if len(results) == 1:
            self.export_completed.emit(results[0])
            if results[0].success:
                self.accept()
        else:
            self.export_completed.emit(results)
            if all(r.success for r in results):
                self.accept()

    def _on_export(self) -> None:
        """Build requests and perform exports (sequentially for multi-format)."""
        source = self._selected_source()
        formats = self._selected_formats()
        if source is None or not formats:
            return

        chosen_path = Path(self._path_edit.text().strip())

        # Collect destinations first
        destinations = []
        for fmt in formats:
            if len(formats) == 1:
                destinations.append(chosen_path)
            else:
                from app.core.export_metadata import get_metadata
                from app.core.export_path import normalize_export_path
                meta = get_metadata(fmt)
                destinations.append(Path(normalize_export_path(str(chosen_path), meta)))

        # Validate destinations
        from app.core.export_validation import validate_export_destinations
        validation = validate_export_destinations(destinations)

        if not validation.valid:
            from app.ui.dialogs.confirm_dialog import ConfirmDialog
            msg = "Export failed validation:\n"
            if validation.duplicate_paths:
                msg += "\n- Multiple formats target the exact same output file."
            for err in validation.errors:
                msg += f"\n- {err}"
            ConfirmDialog.error(self.window(), "Export Error", msg)
            return

        # Check overwrite
        if validation.existing_files:
            from app.ui.dialogs.confirm_dialog import ConfirmDialog
            if len(validation.existing_files) == 1:
                msg = f"The file '{validation.existing_files[0].name}' already exists.\n\nDo you want to replace it?"
            else:
                msg = f"{len(validation.existing_files)} files already exist.\n\nDo you want to replace them?"
                
            if not ConfirmDialog.ask(self.window(), "Confirm Save As", message=msg):
                return

        # Build requests now that validation passed
        requests = []
        case_details = self._build_case_details()

        for fmt, destination in zip(formats, destinations):
            group = None
            if source == ExportSource.SELECTED_DUPLICATE_GROUP and self._export_session.selected_group_id:
                if self._session.duplicate_analysis:
                    group = next((g for g in self._session.duplicate_analysis.duplicate_groups if g.digest == self._export_session.selected_group_id), None)
            
            # Build ExportRequest using the filtered results from the session
            results_for_export = self._export_session.get_results_for_preview()

            request = ExportRequest(
                session=self._session,
                source=source,
                format=fmt,
                metadata=self._build_metadata(),
                destination=destination,
                selected_results=results_for_export if source in (ExportSource.SELECTED_FILES, ExportSource.FILTERED_RESULTS) else [],
                selected_group=group,
                author=self._manifest_author,
                case_details=case_details,
            )
            requests.append(request)

        self._set_exporting_state(True)
        
        with CheckpointTracker("Export_Worker_launch"):
            if hasattr(self, "_worker") and self._worker:
                if self._worker.isRunning():
                    return
                self._worker.deleteLater()
                
            self._worker = ExportWorker(self._service, requests, self)
            self._worker.finished_exports.connect(self._on_export_finished)
            self._worker.start()

    @property
    def export_folder(self) -> str:
        """The destination folder (parent of the chosen path) for persisting
        the last-used export location."""
        path_text = self._path_edit.text().strip()
        if not path_text:
            return ""
        return str(Path(path_text).parent)
