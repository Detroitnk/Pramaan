"""Structured logging configuration.

Sets up application-wide logging exactly as specified in
``.ai-docs/LOGGING_STRATEGY.md``:

* A rotating file handler (10 MB x 5 backups) writing JSON lines.
* A human-readable console handler for development.
* Per-module loggers via ``logging.getLogger(__name__)``.
* Path sanitization helpers so evidence data never reaches the logs.

``print()`` is never used anywhere in the application; every module logs
through the standard :mod:`logging` package.
"""

from __future__ import annotations

import json
import logging
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

#: 10 MB per file, keep 5 rotated backups -> 60 MB max total.
_MAX_BYTES: int = 10 * 1024 * 1024
_BACKUP_COUNT: int = 5

_configured: bool = False


class JsonLineFormatter(logging.Formatter):
    """Formats each record as a single JSON object (one line).

    Extra structured fields can be attached to a record via ``extra={...}``;
    any non-standard attributes are merged into the emitted object.
    """

    _RESERVED = frozenset(
        vars(logging.makeLogRecord({})).keys()
    ) | {"message", "asctime"}

    def format(self, record: logging.LogRecord) -> str:
        # Build an ISO-8601-ish timestamp with milliseconds.  ``%03d`` is not
        # a valid strftime directive; compute millis from the record instead.
        ct = self.converter(record.created)
        ts_base = time.strftime("%Y-%m-%dT%H:%M:%S", ct)
        ms = int(record.msecs)
        ts = f"{ts_base}.{ms:03d}Z"
        payload: dict[str, object] = {
            "ts": ts,
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        for key, value in record.__dict__.items():
            if key not in self._RESERVED and not key.startswith("_"):
                payload[key] = value
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


class ConsoleFormatter(logging.Formatter):
    """Compact, aligned console format for development readability."""

    def __init__(self) -> None:
        super().__init__(
            fmt="%(asctime)s.%(msecs)03d [%(levelname)-5s] %(name)s -- %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )


def configure_logging(
    log_dir: Path,
    level: int = logging.INFO,
    console: bool = True,
) -> None:
    """Configure the root logger with rotating file + optional console output.

    Idempotent: calling more than once has no additional effect. This must be
    called before any other application code runs (see
    ``.ai-docs/APPLICATION_LIFECYCLE.md`` -- Startup).

    Args:
        log_dir: Directory to write ``pramaan.log`` into (created if absent).
        level: Root log level (``logging.INFO`` for release, ``DEBUG`` for dev).
        console: When ``True``, also emit a human-readable stream to stderr.
    """
    global _configured
    if _configured:
        return

    log_dir.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger()
    root.setLevel(level)

    file_handler = RotatingFileHandler(
        filename=str(log_dir / "pramaan.log"),
        maxBytes=_MAX_BYTES,
        backupCount=_BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setFormatter(JsonLineFormatter())
    root.addHandler(file_handler)

    if console:
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(ConsoleFormatter())
        root.addHandler(stream_handler)

    _configured = True


def sanitize_path(path: str, base_path: str | None = None) -> str:
    """Reduce a path to a log-safe form.

    Returns the path relative to ``base_path`` when possible, otherwise just the
    basename. Prevents absolute filesystem paths (information disclosure) from
    entering the logs (see ``.ai-docs/LOGGING_STRATEGY.md`` -- Sanitization).
    """
    if base_path:
        try:
            return str(Path(path).relative_to(base_path))
        except ValueError:
            pass
    return Path(path).name
