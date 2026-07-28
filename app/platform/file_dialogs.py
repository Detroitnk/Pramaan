"""Native file and folder dialogs.

Thin wrappers over the UI framework's native dialogs so the rest of the app
never imports Qt dialog classes directly. On Windows these resolve to the real
OS common dialogs; PySide6 provides native dialogs on every platform.

Qt is imported lazily inside each function so this module can be imported in
headless environments (tests, CI) without a display.
"""

from __future__ import annotations

from typing import Any


def open_folder(parent: Any = None, title: str = "Select Folder to Scan", initial_dir: str = "") -> str | None:
    """Open a native folder-picker dialog.

    Args:
        parent: Parent widget (or ``None``).
        title: Dialog title.
        initial_dir: Directory to start in.

    Returns:
        The selected folder path, or ``None`` if the user cancelled.
    """
    from PySide6.QtWidgets import QFileDialog

    path = QFileDialog.getExistingDirectory(
        parent,
        title,
        initial_dir,
        QFileDialog.Option.ShowDirsOnly | QFileDialog.Option.DontResolveSymlinks,
    )
    return path or None


def open_file(
    parent: Any = None,
    title: str = "Open File",
    initial_dir: str = "",
    name_filter: str = "All Files (*.*)",
) -> str | None:
    """Open a native file-open dialog. Returns the path or ``None``."""
    from PySide6.QtWidgets import QFileDialog

    path, _ = QFileDialog.getOpenFileName(parent, title, initial_dir, name_filter)
    return path or None


import typing

if typing.TYPE_CHECKING:
    from app.core.export_metadata import ExportFormatMetadata


def save_file(
    parent: Any = None,
    title: str = "Save File",
    initial_dir: str = "",
    name_filter: str = "All Files (*.*)",
    metadata: "ExportFormatMetadata | None" = None,
) -> str | None:
    """Open a native file-save dialog. Returns the chosen path or ``None``."""
    from PySide6.QtWidgets import QFileDialog

    selected_filter_str = ""
    if metadata is not None:
        from app.core.export_metadata import build_dialog_filter, selected_filter
        name_filter = build_dialog_filter(metadata)
        selected_filter_str = selected_filter(metadata)
    else:
        # Fallback for backward compatibility
        selected_filter_str = name_filter

    path, _ = QFileDialog.getSaveFileName(
        parent, title, initial_dir, name_filter, selected_filter_str
    )
    return path or None
