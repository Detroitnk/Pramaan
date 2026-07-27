"""Application status bar.

A quiet, single-row status bar: a colored state dot + status text on the left,
and compact metric zones (algorithm, files, elapsed) plus the version on the
right. Zones are separated by soft middots and use muted, caption-scale type so
the bar reads as ambient information, not chrome.
"""

from __future__ import annotations

from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel

from app.constants import DESKTOP_VERSION
from app.ui.themes.theme_manager import current_theme


class StatusBar(QFrame):
    """A single-row ambient status bar with labelled zones."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setProperty("role", "statusbar")
        self.setFixedHeight(28)

        t = current_theme()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(t.spacing.lg, 0, t.spacing.lg, 0)
        layout.setSpacing(t.spacing.inline_gap)

        self._dot = QLabel("\u25cf")
        self._dot.setProperty("dot", "ready")
        self._status = QLabel("Ready")
        self._status.setProperty("role", "caption")

        self._algorithm = QLabel("")
        self._files = QLabel("")
        self._elapsed = QLabel("")
        self._version = QLabel(f"v{DESKTOP_VERSION}")
        for lbl in (self._algorithm, self._files, self._elapsed, self._version):
            lbl.setProperty("role", "caption")

        layout.addWidget(self._dot)
        layout.addWidget(self._status)
        layout.addStretch(1)

        # Right-side metrics with subtle separators.
        self._metrics = [self._algorithm, self._files, self._elapsed]
        for i, widget in enumerate(self._metrics):
            layout.addWidget(widget)
            if i < len(self._metrics) - 1:
                layout.addWidget(self._dotsep())

        layout.addWidget(self._pipe_sep())
        layout.addWidget(self._version)

    @staticmethod
    def _dotsep() -> QLabel:
        sep = QLabel("\u00b7")
        sep.setProperty("role", "muted")
        return sep

    @staticmethod
    def _pipe_sep() -> QLabel:
        sep = QLabel("\u2502")
        sep.setProperty("role", "muted")
        return sep

    def _repolish_dot(self) -> None:
        self._dot.style().unpolish(self._dot)
        self._dot.style().polish(self._dot)

    def set_status(self, text: str, state: str = "ready") -> None:
        """Set the status text and dot state (``ready``/``busy``/``error``/``idle``)."""
        self._status.setText(text)
        self._dot.setProperty("dot", state)
        self._repolish_dot()

    def set_algorithm(self, text: str) -> None:
        self._algorithm.setText(text)

    def set_files(self, text: str) -> None:
        self._files.setText(text)

    def set_elapsed(self, text: str) -> None:
        self._elapsed.setText(text)
