"""Modal dialog windows.

About, error, and confirmation dialogs used across the application. Dialogs are
self-contained and depend only on the UI framework and constants -- never on
services -- so they can be shown from anywhere (see
``.ai-docs/ERROR_HANDLING.md`` -- Error Display Methods).
"""

from __future__ import annotations

from app.ui.dialogs.about_dialog import AboutDialog
from app.ui.dialogs.error_dialog import ErrorDialog
from app.ui.dialogs.confirm_dialog import ConfirmDialog

__all__ = ["AboutDialog", "ErrorDialog", "ConfirmDialog"]
