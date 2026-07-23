"""Global safe-mode and diagnostic-mode flags.

Set once before Qt starts; read-only after.  This module has **zero** imports
from ``app`` so it is safe to import from absolutely anywhere — including
modules that run before Qt or the logging subsystem are initialised.
"""

from __future__ import annotations

_SAFE_MODE: bool = False
_DIAGNOSTIC_MODE: bool = False


def set_safe_mode(value: bool) -> None:
    """Enable or disable safe mode (skips update check, disables auto-features)."""
    global _SAFE_MODE
    _SAFE_MODE = value


def is_safe_mode() -> bool:
    """Return ``True`` when the application was launched with ``--safe-mode``."""
    return _SAFE_MODE


def set_diagnostic_mode(value: bool) -> None:
    """Enable or disable diagnostic mode (activates verbose checkpoint logging)."""
    global _DIAGNOSTIC_MODE
    _DIAGNOSTIC_MODE = value


def is_diagnostic_mode() -> bool:
    """Return ``True`` when the application was launched with ``--diagnostic``."""
    return _DIAGNOSTIC_MODE
