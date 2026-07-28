"""Confirmation dialog.

A yes/no confirmation used for potentially disruptive actions (exit, cancel a
running scan). Returns a simple boolean so callers stay terse. See
``.ai-docs/APPLICATION_LIFECYCLE.md`` -- Pre-Close Checks.
"""

from __future__ import annotations

from PySide6.QtWidgets import QMessageBox


class ConfirmDialog:
    """Thin helper around a standard yes/no message box."""

    @staticmethod
    def ask(
        parent,
        title: str,
        message: str,
        confirm_text: str = "Yes",
        cancel_text: str = "Cancel",
    ) -> bool:
        """Show a modal confirmation. Returns ``True`` if the user confirmed."""
        box = QMessageBox(parent)
        from app.ui.effects import apply_shadow
        apply_shadow(box)
        box.setWindowTitle(title)
        box.setText(message)
        box.setIcon(QMessageBox.Icon.Question)
        confirm = box.addButton(confirm_text, QMessageBox.ButtonRole.AcceptRole)
        box.addButton(cancel_text, QMessageBox.ButtonRole.RejectRole)
        box.exec()
        return box.clickedButton() is confirm

    @staticmethod
    def error(
        parent,
        title: str,
        message: str,
        close_text: str = "OK",
    ) -> None:
        """Show a modal error message with application styling."""
        box = QMessageBox(parent)
        from app.ui.effects import apply_shadow
        apply_shadow(box)
        box.setWindowTitle(title)
        box.setText(message)
        box.setIcon(QMessageBox.Icon.Critical)
        box.addButton(close_text, QMessageBox.ButtonRole.AcceptRole)
        box.exec()
