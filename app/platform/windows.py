"""Windows-specific integration.

Handles per-monitor DPI awareness and the AppUserModelID (so the taskbar groups
windows and shows the correct icon). Every function is a no-op on non-Windows
hosts, allowing development on macOS/Linux without conditionals at the call site
(see ``.ai-docs/APPLICATION_LIFECYCLE.md`` -- Platform Setup).
"""

from __future__ import annotations

import logging
import sys

from app.constants import APP_ID

logger = logging.getLogger(__name__)


def set_dpi_awareness() -> None:
    """Enable per-monitor-v2 DPI awareness on Windows.

    Must be called before any window is created. No-op off Windows.
    """
    if sys.platform != "win32":
        return
    try:
        import ctypes

        # PROCESS_PER_MONITOR_DPI_AWARE = 2 (Windows 8.1+).
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # type: ignore[attr-defined]
        logger.debug("Set per-monitor DPI awareness")
    except Exception as exc:  # pragma: no cover - platform dependent
        logger.warning("Could not set DPI awareness: %s", exc)


def set_app_user_model_id() -> None:
    """Set the explicit AppUserModelID so the taskbar identifies the app.

    No-op off Windows.
    """
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(  # type: ignore[attr-defined]
            APP_ID
        )
        logger.debug("Set AppUserModelID to %s", APP_ID)
    except Exception as exc:  # pragma: no cover - platform dependent
        logger.warning("Could not set AppUserModelID: %s", exc)


def initialize() -> None:
    """Run all Windows platform initialization steps (safe on any OS)."""
    set_dpi_awareness()
    set_app_user_model_id()
