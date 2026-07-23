"""Application-wide constants for FolderHash Desktop.

Centralizes identity, versioning, window dimensions, view identifiers, and
event-type names so magic values never leak into the codebase. The engine
version is imported from the bundled CLI engine -- it is never hard-coded here
(single source of truth, see ``.ai-docs/BUILD_SYSTEM.md``).
"""

from __future__ import annotations

from folderhash.config import APP_VERSION as _ENGINE_VERSION

# -- Identity -----------------------------------------------------------------
APP_NAME: str = "Pramaan"
APP_NAME_HINDI: str = "प्रमाण"
APP_NAME_EN: str = "PRAMAAN" 
APP_TAGLINE: str = "Digital Integrity Suite"
APP_DESCRIPTION: str = "Pramaan is a professional Digital Integrity Suite for generating, verifying, and preserving cryptographic evidence with long-term reproducibility."
APP_COPYRIGHT_TEXT: str = "© 2026 Pramaan. All rights reserved."
APP_WEBSITE: str = "https://github.com/Detroitnk/Pramaan"

APP_ID: str = "Pramaan"  # used for AppData folder + Windows AppUserModelID
ORG_NAME: str = "Pramaan"
APP_DEVELOPER: str = "Nishant Kumar"
LICENSE_NAME: str = "MIT License"
GITHUB_URL: str = "https://github.com/Detroitnk/Pramaan"
DOCUMENTATION_URL: str = "https://github.com/Detroitnk/Pramaan#readme"

# -- Versioning ---------------------------------------------------------------
#: Desktop application version (independent of the engine version).
#: This is the first Desktop build.
try:
    from app._version import __version__ as _DESKTOP_VERSION
except ImportError:
    _DESKTOP_VERSION = "1.8.0"

DESKTOP_VERSION: str = _DESKTOP_VERSION
#: CLI engine version -- imported from the bundled engine, never hard-coded.
ENGINE_VERSION: str = _ENGINE_VERSION

# -- Window dimensions (defaults; persisted values may override) --------------
DEFAULT_WINDOW_WIDTH: int = 1280
DEFAULT_WINDOW_HEIGHT: int = 800
MIN_WINDOW_WIDTH: int = 800
MIN_WINDOW_HEIGHT: int = 600
DEFAULT_SIDEBAR_WIDTH: int = 250
MIN_SIDEBAR_WIDTH: int = 180
MAX_SIDEBAR_WIDTH: int = 400

# -- View identifiers ---------------------------------------------------------
VIEW_DASHBOARD: str = "dashboard"
VIEW_SCAN: str = "scan"
VIEW_VERIFY: str = "verify"
VIEW_REPORT: str = "report"
VIEW_EXPORT: str = "export"
VIEW_DUPLICATES: str = "duplicates"
VIEW_SETTINGS: str = "settings"

#: Ordered navigation items: (view id, display label).
#: The order defines sidebar order and the Alt+1..7 accelerators.
NAV_ITEMS: tuple[tuple[str, str], ...] = (
    (VIEW_DASHBOARD, "Dashboard"),
    (VIEW_SCAN, "Scan"),
    (VIEW_VERIFY, "Verify"),
    (VIEW_EXPORT, "Export"),
    (VIEW_DUPLICATES, "Duplicates"),
    (VIEW_SETTINGS, "Settings"),
)

# -- Event bus event types (see .ai-docs/API_SURFACE.md) ----------------------
EVT_SCAN_STARTED: str = "scan.started"
EVT_SCAN_PROGRESS: str = "scan.progress"
EVT_SCAN_COMPLETE: str = "scan.complete"
EVT_SCAN_ERROR: str = "scan.error"
EVT_SCAN_CANCELLED: str = "scan.cancelled"
EVT_VERIFY_STARTED: str = "verify.started"
EVT_VERIFY_PROGRESS: str = "verify.progress"
EVT_VERIFY_COMPLETE: str = "verify.complete"
EVT_VERIFY_ERROR: str = "verify.error"
EVT_VERIFY_CANCELLED: str = "verify.cancelled"
EVT_CONFIG_CHANGED: str = "config.changed"
EVT_THEME_CHANGED: str = "theme.changed"
EVT_EXPORT_COMPLETE: str = "export.complete"
EVT_WINDOW_CLOSING: str = "window.closing"
#: Emitted by the startup update check when a newer, non-skipped version
#: exists. Payload: the UpdateCheckResult.
EVT_UPDATE_AVAILABLE: str = "update.available"

# -- Desktop exit codes (see .ai-docs/DATA_MODELS.md) -------------------------
EXIT_SUCCESS: int = 0
EXIT_ERROR: int = 1
EXIT_RESTART: int = 2
EXIT_CRASH: int = 3

# -- Animation Durations ------------------------------------------------------
ANIM_SUCCESS_TRANSITION_MS: int = 300
ANIM_COMPLETION_FADE_MS: int = 500
