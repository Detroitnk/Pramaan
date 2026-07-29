"""Scan progress panel.

Visualizes live scan progress: an animated percentage bar plus file counter,
byte counter, current file (truncated with a full-path tooltip), elapsed time,
ETA, and throughput. Provides Cancel (functional) and Pause/Resume (disabled
placeholders for a future phase, per the project brief).

The panel is a passive view: it renders whatever :meth:`update_progress` is
given. All values arrive from :class:`~app.models.progress.ProgressEvent` on the
UI thread via the event bus -- the panel does no work itself.
"""

from __future__ import annotations

import time

from PySide6.QtCore import QSize, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
)

from app.models.progress import ProgressEvent
from app.ui.icons import make_icon
from app.utils.formatters import (
    format_duration,
    format_eta,
    format_size,
    format_throughput,
    shorten_path,
)
from app.ui.themes.theme_manager import current_theme


class ProgressPanel(QFrame):
    """Reusable progress visualization with cancel/pause/resume controls."""

    #: Emitted when the user clicks Cancel.
    cancel_requested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setProperty("role", "card")
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        
        from app.ui.themes.theme_manager import current_theme
        t = current_theme()

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 18, 20, 18)
        outer.setSpacing(14)

        # Header row: title + percentage + control buttons.
        header = QHBoxLayout()
        header.setSpacing(t.spacing.field_gap)
        title = QLabel("Scanning")
        title.setProperty("role", "h3")
        header.addWidget(title)

        self._percentage_label = QLabel("0%")
        self._percentage_label.setProperty("role", "secondary")
        header.addWidget(self._percentage_label)

        header.addStretch(1)

        self._pause_btn = self._tool("pause", "Pause (coming soon)", enabled=False)
        self._resume_btn = self._tool("play", "Resume (coming soon)", enabled=False)
        self._cancel_btn = QPushButton("Cancel")
        self._cancel_btn.setProperty("variant", "danger")
        self._cancel_btn.setIcon(make_icon("x", tone="status_error"))
        self._cancel_btn.setIconSize(QSize(t.sizing.icon_sm, t.sizing.icon_sm))
        self._cancel_btn.clicked.connect(self.cancel_requested.emit)
        header.addWidget(self._pause_btn)
        header.addWidget(self._resume_btn)
        header.addWidget(self._cancel_btn)
        outer.addLayout(header)

        # Progress bar.
        self._bar = QProgressBar()
        self._bar.setRange(0, 100)
        self._bar.setValue(0)
        self._bar.setTextVisible(False)
        self._bar.setAccessibleName("Scan progress")
        outer.addWidget(self._bar)

        # Current file line.
        self._current_file = QLabel("Preparing...")
        self._current_file.setProperty("role", "mono")
        self._current_file.setAccessibleName("Currently processing file")
        outer.addWidget(self._current_file)

        # Metrics row: horizontal chips.
        metrics_row = QHBoxLayout()
        metrics_row.setSpacing(t.spacing.section_spacing)
        self._files_value = self._stat_chip(metrics_row, "Files")
        self._bytes_value = self._stat_chip(metrics_row, "Data")
        self._elapsed_value = self._stat_chip(metrics_row, "Elapsed")
        self._eta_value = self._stat_chip(metrics_row, "ETA")
        self._speed_value = self._stat_chip(metrics_row, "Speed")
        metrics_row.addStretch(1)
        outer.addLayout(metrics_row)

    def _tool(self, icon_name: str, tooltip: str, enabled: bool) -> QToolButton:
        from app.ui.themes.theme_manager import current_theme
        t = current_theme()
        btn = QToolButton()
        btn.setIcon(make_icon(icon_name))
        btn.setIconSize(QSize(t.sizing.icon_sm, t.sizing.icon_sm))
        btn.setEnabled(enabled)
        btn.setToolTip(tooltip)
        return btn

    def _stat_chip(self, layout: QHBoxLayout, label_text: str) -> QLabel:
        """Create a compact label + value pair inline."""
        t = current_theme()
        chip = QFrame()
        chip_layout = QHBoxLayout(chip)
        chip_layout.setContentsMargins(0, 0, 0, 0)
        chip_layout.setSpacing(t.spacing.xs)
        caption = QLabel(label_text)
        caption.setProperty("role", "caption")
        value = QLabel("--")
        value.setProperty("role", "secondary")
        chip_layout.addWidget(caption)
        chip_layout.addWidget(value)
        layout.addWidget(chip)
        return value

    # -- Public API -----------------------------------------------------------
    def reset(self, total_files: int, total_bytes: int) -> None:
        """Reset the panel at the start of a scan."""
        self._bar.setRange(0, 100)
        self._bar.setValue(0)
        self._percentage_label.setText("0%")
        self._current_file.setText("Preparing...")
        self._files_value.setText(f"0 / {total_files:,}")
        self._bytes_value.setText(f"0 B / {format_size(total_bytes)}")
        self._elapsed_value.setText("0.00 s")
        self._eta_value.setText("--")
        self._speed_value.setText("0 B/s")
        self.set_active(True)
        self.set_success_state(False)

    def set_success_state(self, is_success: bool) -> None:
        """Toggle the progress bar to its success color theme."""
        variant = "success" if is_success else ""
        if self._bar.property("variant") != variant:
            self._bar.setProperty("variant", variant)
            self._bar.style().unpolish(self._bar)
            self._bar.style().polish(self._bar)

    def update_progress(self, event: ProgressEvent) -> None:
        """Render a progress event (called on the UI thread)."""
        now = time.perf_counter()
        if event.percentage < 100.0 and (now - getattr(self, "_last_update", 0.0) < 0.1):
            return
        self._last_update = now

        pct = int(event.percentage)
        self._bar.setValue(pct)
        self._bar.setAccessibleDescription(f"{pct}% complete")
        self._percentage_label.setText(f"{pct}%")
        self._current_file.setText(shorten_path(event.current_file or "", 80))
        self._current_file.setToolTip(event.current_file or "")
        self._current_file.setAccessibleDescription(event.current_file or "")
        self._files_value.setText(f"{event.processed:,} / {event.total:,}")
        self._bytes_value.setText(
            f"{format_size(event.bytes_processed)} / {format_size(event.total_bytes)}"
        )
        self._elapsed_value.setText(format_duration(event.elapsed_seconds))
        self._eta_value.setText(format_eta(event.estimated_remaining))
        self._speed_value.setText(format_throughput(event.bytes_per_second))

    def set_active(self, active: bool) -> None:
        """Toggle the cancel button (disabled once a scan is no longer running)."""
        self._cancel_btn.setEnabled(active)

    def set_finished_label(self, text: str) -> None:
        """Replace the current-file line with a terminal status message."""
        self._current_file.setText(text)
        self._current_file.setToolTip(text)
