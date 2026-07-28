"""Error dialog.

Presents errors with the three-part structure mandated by
``.ai-docs/ERROR_HANDLING.md``: what happened, why (collapsible detail), and what
to do next. Raw tracebacks are never shown here -- they go to the log. An
optional error code (e.g. ``FH-2000``) can be surfaced for support.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QTextEdit,
    QVBoxLayout,
)

from app.ui.themes.theme_manager import current_theme


class ErrorDialog(QDialog):
    """Modal error dialog with an optional collapsible detail section."""

    def __init__(
        self,
        message: str,
        detail: str = "",
        recovery: str = "",
        code: str = "",
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Error")
        self.setMinimumWidth(460)

        t = current_theme()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(t.spacing.card_padding_v, t.spacing.card_padding_v, t.spacing.card_padding_v, t.spacing.card_padding_v)
        layout.setSpacing(t.spacing.md)

        from app.ui.effects import apply_shadow
        apply_shadow(self)

        heading = QLabel(message)
        heading.setProperty("role", "h3")
        heading.setWordWrap(True)
        heading.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        heading.setAccessibleName("Error message")
        heading.setAccessibleDescription(message)
        layout.addWidget(heading)

        if recovery:
            recovery_label = QLabel(recovery)
            recovery_label.setProperty("role", "secondary")
            recovery_label.setWordWrap(True)
            layout.addWidget(recovery_label)

        if detail:
            detail_box = QTextEdit()
            detail_box.setReadOnly(True)
            detail_box.setPlainText(detail)
            detail_box.setMaximumHeight(120)
            layout.addWidget(detail_box)

        if code:
            code_label = QLabel(f"Error code: {code}")
            code_label.setProperty("role", "muted")
            layout.addWidget(code_label)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)

    @staticmethod
    def show_error(
        parent,
        message: str,
        detail: str = "",
        recovery: str = "",
        code: str = "",
    ) -> None:
        """Convenience: construct and modally show an error dialog."""
        dialog = ErrorDialog(message, detail, recovery, code, parent)
        dialog.exec()
