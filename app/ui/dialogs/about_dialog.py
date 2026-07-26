"""About dialog.

Shows the application identity and environment exactly as the project brief
requires: product name, Desktop version, developer, license, CLI engine version,
Python version, and OS. All values are real -- none are faked (see the brief's
ABOUT WINDOW and DASHBOARD "no fake data" rules).
"""

from __future__ import annotations

import platform

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QLabel,
    QVBoxLayout,
)

from app.ui.themes.theme_manager import current_theme

from app.constants import (
    APP_NAME,
    DESKTOP_VERSION,
    APP_DEVELOPER,
    ENGINE_VERSION,
    LICENSE_NAME,
    APP_TAGLINE,
)
from app.ui.widgets.update_panel import UpdatePanel


class AboutDialog(QDialog):
    """Modal dialog presenting version and system information."""

    def __init__(self, parent=None, update_service=None, request_close=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"About {APP_NAME}")
        self.setMinimumWidth(420)

        t = current_theme()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(t.spacing.dialog_margin, t.spacing.dialog_margin, t.spacing.dialog_margin, t.spacing.dialog_margin)
        layout.setSpacing(t.spacing.section_gap)

        title = QLabel(APP_NAME)
        title.setProperty("role", "h1")
        layout.addWidget(title)

        subtitle = QLabel(APP_TAGLINE)
        subtitle.setProperty("role", "secondary")
        layout.addWidget(subtitle)

        # Safe-mode badge (v1.8.0) — shown when --safe-mode is active
        from app.diagnostics import runtime as _diag_runtime

        if _diag_runtime.is_safe_mode():
            safe_badge = QLabel("SAFE MODE")
            safe_badge.setProperty("role", "chip")
            # Defer exception: #000000 kept literal for contrast; #f59e0b migrated to status_warning
            safe_badge.setStyleSheet(
                f"QLabel {{ background-color: {t.colors.status_warning}; color: #000000; }}"
            )
            safe_badge.setAlignment(Qt.AlignmentFlag.AlignLeft)
            layout.addWidget(safe_badge)

        form = QFormLayout()
        form.setSpacing(8)
        form.addRow(self._key("Version"), self._value(DESKTOP_VERSION))
        form.addRow(self._key("Developer"), self._value(APP_DEVELOPER))
        form.addRow(self._key("License"), self._value(LICENSE_NAME))
        form.addRow(self._key("CLI Engine"), self._value(ENGINE_VERSION))
        form.addRow(self._key("Python"), self._value(platform.python_version()))
        form.addRow(self._key("OS"), self._value(self._os_string()))
        layout.addLayout(form)

        # Software updates -- manual "Check for Updates" panel plus the verified
        # download/verify/install flow (all through the injected UpdateService).
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setFrameShadow(QFrame.Shadow.Sunken)
        layout.addWidget(separator)
        layout.addWidget(
            UpdatePanel(service=update_service, request_close=request_close, parent=self)
        )

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)

    @staticmethod
    def _os_string() -> str:
        try:
            return f"{platform.system()} {platform.release()} ({platform.machine()})"
        except Exception:  # noqa: BLE001 - never let About crash
            return platform.platform()

    def _key(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setProperty("role", "secondary")
        return label

    def _value(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        return label
