"""Bundled resource resolution.

Resolves paths to bundled assets (icons, splash) whether running from source or
from a PyInstaller one-dir bundle (where data files live under ``sys._MEIPASS``).
Keeping this logic in one place means views/dialogs never hard-code asset paths.
"""

from __future__ import annotations

import sys
from pathlib import Path


def resource_root() -> Path:
    """Return the directory that contains bundled resources (``assets/``)."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:  # PyInstaller bundle
        return Path(meipass)
    return Path(__file__).resolve().parents[2]


def asset_path(*parts: str) -> Path:
    """Return the path to an asset under ``assets/`` (e.g. ``"icons", "icon.ico"``)."""
    return resource_root() / "assets" / Path(*parts)


def app_icon_path() -> Path:
    """Return the application icon path (``.ico`` on all platforms Qt supports)."""
    return asset_path("icons", "icon.ico")
