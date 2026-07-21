"""Application data paths and portable-mode detection.

Resolves where configuration, history, sessions, logs, temp files, and crash
reports live. Two modes are supported (see ``.ai-docs/DESKTOP_ARCHITECTURE.md``):

* **Installed**: data under ``%APPDATA%/FolderHash`` (or the OS equivalent).
* **Portable**: when a ``portable.marker`` file sits next to the executable,
  all data is stored under ``./data`` relative to the application directory.

The resolver is OS-aware but never Windows-only: on macOS/Linux it falls back to
sensible user-data locations so the app is developable anywhere.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from app.constants import APP_ID

#: Name of the marker file that, when present beside the app, enables portable
#: mode.
PORTABLE_MARKER: str = "portable.marker"


def application_dir() -> Path:
    """Return the directory the application runs from.

    For a PyInstaller bundle this is the directory of the executable; for a
    source checkout it is the ``folderhash-desktop`` project root.
    """
    if getattr(sys, "frozen", False):  # PyInstaller
        return Path(sys.executable).resolve().parent
    # Source layout: this file is app/platform/paths.py -> project root is 3 up.
    return Path(__file__).resolve().parents[2]


def is_portable() -> bool:
    """Return ``True`` when the portable marker exists beside the application."""
    return (application_dir() / PORTABLE_MARKER).exists()


def _os_appdata_root() -> Path:
    """Return the per-user application-data root for the current OS."""
    if sys.platform == "win32":
        base = os.environ.get("APPDATA")
        if base:
            return Path(base)
        return Path.home() / "AppData" / "Roaming"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support"
    # Linux / other: honor XDG_CONFIG_HOME.
    xdg = os.environ.get("XDG_CONFIG_HOME")
    if xdg:
        return Path(xdg)
    return Path.home() / ".config"


def _os_localappdata_root() -> Path:
    """Return the per-user local (non-roaming) data root for the current OS."""
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA")
        if base:
            return Path(base)
        return Path.home() / "AppData" / "Local"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Caches"
    xdg = os.environ.get("XDG_CACHE_HOME")
    if xdg:
        return Path(xdg)
    return Path.home() / ".cache"


def data_dir() -> Path:
    """Return the root data directory (roaming config/history/sessions/logs)."""
    if is_portable():
        return application_dir() / "data"
    return _os_appdata_root() / APP_ID


def local_data_dir() -> Path:
    """Return the root local data directory (temp files)."""
    if is_portable():
        return application_dir() / "data"
    return _os_localappdata_root() / APP_ID


def config_file() -> Path:
    """Path to ``config.json``."""
    return data_dir() / "config.json"


def config_backup_file() -> Path:
    """Path to the last-known-good config backup."""
    return data_dir() / "config.json.bak"


def history_file() -> Path:
    """Path to ``history.json``."""
    return data_dir() / "history.json"


def pinned_folders_file() -> Path:
    """Path to ``pinned_folders.json``."""
    return data_dir() / "pinned_folders.json"


def export_history_file() -> Path:
    """Path to ``export_history.json``."""
    return data_dir() / "export_history.json"


def migration_metadata_file() -> Path:
    """Path to ``migration_metadata.json``."""
    return data_dir() / "migration_metadata.json"


def sessions_dir() -> Path:
    """Directory holding persisted scan sessions."""
    return data_dir() / "sessions"


def sessions_cache_file() -> Path:
    """Path to ``sessions_cache.pkl``."""
    return data_dir() / "sessions_cache.pkl"


def logs_dir() -> Path:
    """Directory holding rotating log files."""
    return data_dir() / "logs"


def migration_audit_log_file() -> Path:
    """Path to ``migration_audit.log``."""
    return logs_dir() / "migration_audit.log"


def temp_dir() -> Path:
    """Directory holding temporary files (cleaned on startup/shutdown)."""
    return local_data_dir() / "temp"


def crash_dir() -> Path:
    """Directory holding crash reports."""
    return data_dir() / "crash"


def ensure_directories() -> None:
    """Create all standard data directories if they do not yet exist."""
    for directory in (
        data_dir(),
        local_data_dir(),
        sessions_dir(),
        logs_dir(),
        temp_dir(),
        crash_dir(),
    ):
        directory.mkdir(parents=True, exist_ok=True)
