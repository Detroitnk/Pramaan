"""Separate diagnostic log handler.

Creates a ``diagnostics.log`` file with its own rotating handler so that
diagnostic checkpoint entries never pollute the main ``pramaan.log``.
Reuses :class:`~app.utils.logging_setup.JsonLineFormatter` for consistency.
"""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

#: 5 MB per file, keep 3 rotated backups → 20 MB max total.
_MAX_BYTES: int = 5 * 1024 * 1024
_BACKUP_COUNT: int = 3

_configured: bool = False


def configure_diagnostic_logging(log_dir: Path) -> None:
    """Set up the ``pramaan.diagnostics`` logger with its own file handler.

    Idempotent — calling more than once has no additional effect.

    The logger has ``propagate=False`` so entries only go to
    ``diagnostics.log``, never to ``pramaan.log`` or the console handler.

    Args:
        log_dir: Directory to write ``diagnostics.log`` into (created if
            absent).
    """
    global _configured
    if _configured:
        return

    log_dir.mkdir(parents=True, exist_ok=True)

    # Lazy import to avoid circular dependency — logging_setup has no app deps.
    from app.utils.logging_setup import JsonLineFormatter

    diag_logger = logging.getLogger("pramaan.diagnostics")
    diag_logger.setLevel(logging.DEBUG)
    diag_logger.propagate = False

    handler = RotatingFileHandler(
        filename=str(log_dir / "diagnostics.log"),
        mode="w",
        maxBytes=_MAX_BYTES,
        backupCount=_BACKUP_COUNT,
        encoding="utf-8",
    )
    handler.setFormatter(JsonLineFormatter())
    diag_logger.addHandler(handler)

    _configured = True
