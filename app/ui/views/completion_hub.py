"""Scan Completion Hub widget."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QClipboard
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.ui.layouts.flow_layout import FlowLayout
from app.ui.components.stat_card import StatCard
from app.ui.models.completion_summary import CompletionSummary
from app.ui.themes.theme_manager import current_theme
from app.utils.formatters import format_size, format_duration
from app.ui.fluent_icons import DialogIcons, make_fluent_icon, make_fluent_pixmap


try:
    from app.diagnostics.instrumentation import instrument_diagnostic, set_state
except ImportError:
    def instrument_diagnostic(*args, **kwargs):
        def decorator(func):
            return func
        return decorator
    def set_state(state):
        pass

# ---------------------------------------------------------------------------
# Local helper widgets — designed for future extraction if needed
# ---------------------------------------------------------------------------

class _ActionButton(QPushButton):
    """A two-line action button: title + subtitle with a leading icon.

    Uses the theme's ``variant`` property so QSS selectors like
    ``QPushButton[variant="primary"]`` apply correctly.
    """

    def __init__(
        self,
        title: str,
        subtitle: str,
        icon_name: DialogIcons,
        variant: str = "secondary",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        # Use "variant" — matches theme QSS selectors (not "role").
        self.setProperty("variant", variant if variant == "primary" else "")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumWidth(240)
        self.setFixedHeight(70)
        from PySide6.QtWidgets import QSizePolicy
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        layout = QHBoxLayout(self)
        # Defer exception: Margins 16, 12 have no semantic token
        layout.setContentsMargins(16, 12, 16, 12)
        # Defer exception: Spacing 12 has no semantic token
        layout.setSpacing(12)

        # Icon
        tone = "on_accent" if variant == "primary" else "muted"
        icon_label = QLabel()
        icon_label.setPixmap(make_fluent_pixmap(icon_name, tone=tone, size=20))
        icon_label.setFixedSize(20, 20)
        icon_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        layout.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignVCenter)

        # Text column
        text_col = QVBoxLayout()
        # Defer exception: Spacing 1 has no semantic token
        text_col.setSpacing(1)
        text_col.setContentsMargins(0, 0, 0, 0)

        title_label = QLabel(title)
        title_label.setProperty("role", "h3")
        title_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        text_col.addWidget(title_label)

        sub_label = QLabel(subtitle)
        sub_label.setProperty("role", "caption")
        sub_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        text_col.addWidget(sub_label)

        layout.addLayout(text_col, 1)

        # Accessibility
        self.setAccessibleName(title)
        self.setAccessibleDescription(subtitle)


# ---------------------------------------------------------------------------
# Main widget
# ---------------------------------------------------------------------------

class CompletionHub(QFrame):
    """The hub displayed after a scan successfully completes.

    Provides a summary of the scan results and primary navigation actions.
    Should be reused via set_summary() to minimize allocations.
    """

    action_export = Signal(str)
    action_view_results = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setProperty("role", "transparent")
        self._summary: CompletionSummary | None = None
        self._build_ui()
        self.hide()

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        t = current_theme()
        layout = QVBoxLayout(self)
        # Defer exception: Margins 24, 24 have no semantic token
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(t.spacing.section_spacing)

        # -- Header -------------------------------------------------------
        header = QVBoxLayout()
        header.setSpacing(t.spacing.field_gap)

        title_row = QHBoxLayout()
        title_row.setSpacing(t.spacing.field_gap)

        self._header_icon = QLabel()
        self._header_icon.setPixmap(make_fluent_pixmap(DialogIcons.SUCCESS, tone="success", size=24))
        self._header_icon.setFixedSize(24, 24)
        title_row.addWidget(self._header_icon, 0, Qt.AlignmentFlag.AlignVCenter)

        title_text = QVBoxLayout()
        # Defer exception: Spacing 2 has no semantic token
        title_text.setSpacing(2)

        self._title_label = QLabel("Scan Completed")
        self._title_label.setProperty("role", "h1")
        title_text.addWidget(self._title_label)

        self._subtitle_label = QLabel()
        self._subtitle_label.setProperty("role", "caption")
        title_text.addWidget(self._subtitle_label)

        title_row.addLayout(title_text, 1)
        header.addLayout(title_row)

        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setProperty("role", "divider")
        header.addWidget(divider)

        layout.addLayout(header)

        # -- Folder row ---------------------------------------------------
        self._folder_frame = QFrame()
        self._folder_frame.setProperty("role", "card")
        self._folder_frame.setFixedHeight(76)

        folder_lay = QHBoxLayout(self._folder_frame)
        # Defer exception: Margins 16, 14 have no semantic token
        folder_lay.setContentsMargins(16, 14, 16, 14)
        # Defer exception: Spacing 12 has no semantic token
        folder_lay.setSpacing(12)

        folder_icon = QLabel()
        folder_icon.setPixmap(make_fluent_pixmap(DialogIcons.FOLDER, tone="muted", size=24))
        folder_icon.setFixedSize(24, 24)
        folder_lay.addWidget(folder_icon, 0, Qt.AlignmentFlag.AlignVCenter)

        folder_text = QVBoxLayout()
        # Defer exception: Spacing 2 has no semantic token
        folder_text.setSpacing(2)

        self._path_label = QLabel()
        self._path_label.setProperty("role", "h3")
        folder_text.addWidget(self._path_label)

        folder_caption = QLabel("Folder")
        folder_caption.setProperty("role", "caption")
        folder_text.addWidget(folder_caption)

        folder_lay.addLayout(folder_text, 1)

        self._btn_copy_folder = QPushButton("Copy")
        self._btn_copy_folder.setIcon(make_fluent_icon(DialogIcons.COPY))
        self._btn_copy_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_copy_folder.clicked.connect(self._on_copy_folder)
        folder_lay.addWidget(self._btn_copy_folder, 0, Qt.AlignmentFlag.AlignVCenter)

        layout.addWidget(self._folder_frame)

        # -- Stat cards ---------------------------------------------------
        self._flow_container = QWidget()
        self._flow_layout = FlowLayout(self._flow_container, margin=0, h_spacing=12, v_spacing=12)

        self._card_files = StatCard("Files", "--", make_fluent_pixmap(DialogIcons.STAT_FILES, tone="info", size=18), variant="info")
        self._card_algo = StatCard("Algorithm", "--", make_fluent_pixmap(DialogIcons.STAT_ALGO, tone="info", size=18), variant="info")
        self._card_processed = StatCard("Processed", "--", make_fluent_pixmap(DialogIcons.STAT_PROCESSED, tone="accent", size=18), variant="accent")
        self._card_completeness = StatCard("Evidence Completeness", "--", make_fluent_pixmap(DialogIcons.SUCCESS, tone="success", size=18), variant="info")
        self._card_warnings = StatCard("Warnings", "0", make_fluent_pixmap(DialogIcons.WARNING, tone="warning", size=18), variant="warning")
        self._card_errors = StatCard("Errors", "0", make_fluent_pixmap(DialogIcons.ERROR, tone="error", size=18), variant="error")

        self._flow_layout.addWidget(self._card_files)
        self._flow_layout.addWidget(self._card_algo)
        self._flow_layout.addWidget(self._card_processed)
        self._flow_layout.addWidget(self._card_completeness)
        self._flow_layout.addWidget(self._card_warnings)
        self._flow_layout.addWidget(self._card_errors)

        layout.addWidget(self._flow_container)

        # -- Evidence Acquisition warning (Phase 1F) ----------------------
        # One aggregated, non-modal banner. Hidden entirely for clean scans so
        # the existing layout is unchanged when every file was acquired.
        self._warning_frame = QFrame()
        self._warning_frame.setProperty("role", "card")
        warn_lay = QHBoxLayout(self._warning_frame)
        # Defer exception: Margins 16, 12 have no semantic token
        warn_lay.setContentsMargins(16, 12, 16, 12)
        # Defer exception: Spacing 12 has no semantic token
        warn_lay.setSpacing(12)

        warn_icon = QLabel()
        warn_icon.setPixmap(make_fluent_pixmap(DialogIcons.WARNING, tone="warning", size=20))
        warn_icon.setFixedSize(20, 20)
        warn_lay.addWidget(warn_icon, 0, Qt.AlignmentFlag.AlignTop)

        warn_text = QVBoxLayout()
        # Defer exception: Spacing 2 has no semantic token
        warn_text.setSpacing(2)
        self._warning_title = QLabel("Evidence Acquisition Warning")
        self._warning_title.setProperty("role", "h3")
        warn_text.addWidget(self._warning_title)
        self._warning_body = QLabel()
        self._warning_body.setProperty("role", "caption")
        self._warning_body.setWordWrap(True)
        warn_text.addWidget(self._warning_body)
        warn_lay.addLayout(warn_text, 1)

        self._warning_frame.hide()
        layout.addWidget(self._warning_frame)

        # -- Next Actions -------------------------------------------------
        actions_heading = QLabel("Next Actions")
        actions_heading.setProperty("role", "h3")
        layout.addWidget(actions_heading)

        actions_container = QWidget()
        actions_layout = QHBoxLayout(actions_container)
        actions_layout.setContentsMargins(0, 0, 0, 0)
        actions_layout.setSpacing(t.spacing.section_gap)

        self._btn_export = _ActionButton(
            "Export Report", "Generate detailed report", DialogIcons.EXPORT, variant="primary",
        )
        self._btn_export.clicked.connect(self._on_export)

        self._btn_view_results = _ActionButton(
            "View Results", "Open scan results", DialogIcons.RESULTS,
        )
        self._btn_view_results.clicked.connect(self._on_view_results)

        actions_layout.addWidget(self._btn_export, 1)
        actions_layout.addWidget(self._btn_view_results, 1)

        layout.addWidget(actions_container, 1)

        # -- Footer -------------------------------------------------------
        footer = QHBoxLayout()
        # Defer exception: Spacing 8 has no semantic token
        footer.setSpacing(8)

        sid_label = QLabel("Session ID:")
        sid_label.setProperty("role", "caption")
        footer.addWidget(sid_label)

        self._session_id_label = QLabel()
        self._session_id_label.setProperty("role", "caption")
        self._session_id_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        footer.addWidget(self._session_id_label)

        self._btn_copy_session = QPushButton("Copy")
        self._btn_copy_session.setIcon(make_fluent_icon(DialogIcons.COPY))
        self._btn_copy_session.clicked.connect(self._on_copy_session)
        footer.addWidget(self._btn_copy_session)

        footer.addStretch()
        layout.addLayout(footer)

    # --------------------------------------------------------- Data binding

    @instrument_diagnostic("UI", "completion_hub_init")
    def set_summary(self, summary: CompletionSummary) -> None:
        """Populate all fields from the completed scan summary."""
        try:
            from app.diagnostics.instrumentation import set_session_id, set_state
            if getattr(summary, "session_id", None):
                set_session_id(summary.session_id)
            set_state("Completion Hub")
        except ImportError:
            pass
        self._summary = summary

        from app.utils.formatters import shorten_path

        algo_str = ", ".join(summary.algorithms)
        elapsed = format_duration(summary.elapsed_seconds)
        data_str = format_size(summary.bytes_processed)

        # Folder
        self._path_label.setText(shorten_path(summary.folder, 80))
        self._folder_frame.setToolTip(summary.folder)

        # Cards
        self._card_files.set_value(f"{summary.files_hashed:,}")
        self._card_algo.set_value(algo_str)
        self._card_processed.set_value(data_str)
        self._card_completeness.set_value(f"{summary.evidence_completeness:.0f}%")
        self._card_warnings.set_value(f"{summary.files_skipped:,}")
        self._card_errors.set_value(f"{summary.errors:,}")

        # Evidence Acquisition warning (Phase 1F): one aggregated, non-modal
        # banner. Shown only when files could not be acquired; hidden otherwise
        # so a clean scan looks exactly as before.
        warning = summary.acquisition_warning
        if warning:
            self._warning_title.setText("Evidence Acquisition Warning")
            self._warning_body.setText(warning)
            self._warning_frame.show()
        else:
            self._warning_frame.hide()

        # Header — status-aware
        if summary.errors > 0 or summary.files_skipped > 0:
            self._title_label.setText("Scan Completed with Warnings/Errors")
            self._header_icon.setPixmap(
                make_fluent_pixmap(DialogIcons.WARNING, tone="warning", size=24)
            )

            parts: list[str] = []
            if summary.errors > 0:
                parts.append(f"{summary.errors} error{'s' if summary.errors != 1 else ''}")
            if summary.files_skipped > 0:
                parts.append(f"{summary.files_skipped} warning{'s' if summary.files_skipped != 1 else ''}")

            status = "Completed with errors" if summary.errors > 0 else "Completed with warnings"
            self._subtitle_label.setText(
                f"{status}  •  {summary.files_hashed:,} files processed  •  {', '.join(parts)}"
            )
        else:
            self._title_label.setText("Scan Completed")
            self._header_icon.setPixmap(
                make_fluent_pixmap(DialogIcons.SUCCESS, tone="success", size=24)
            )
            self._subtitle_label.setText(
                f"Completed successfully  •  {summary.files_hashed:,} files processed  •  {elapsed}"
            )

        # Footer
        self._session_id_label.setText(summary.session_id)

    # ------------------------------------------------------------ Actions
    def _on_copy_folder(self) -> None:
        if self._summary:
            QApplication.clipboard().setText(self._summary.folder, QClipboard.Mode.Clipboard)

    def _on_copy_session(self) -> None:
        if self._summary:
            QApplication.clipboard().setText(self._summary.session_id, QClipboard.Mode.Clipboard)

    def _on_export(self) -> None:
        if self._summary:
            self.action_export.emit(self._summary.session_id)

    def _on_view_results(self) -> None:
        self.action_view_results.emit()

    def hideEvent(self, event) -> None:
        """Make the Hub stateless when hidden to free memory/prevent stale state."""
        super().hideEvent(event)
        self._summary = None
