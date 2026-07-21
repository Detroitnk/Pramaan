"""Quiet-mode formatter wrapper for FolderHash CLI.

Wraps :class:`~folderhash.formatter.ConsoleFormatter` and suppresses
per-file output (``print_result``, ``print_scan_error``) while preserving
the header and summary.  Fatal errors still reach stderr through the
normal exception path.
"""

from __future__ import annotations

from pathlib import Path

from folderhash.formatter import ConsoleFormatter
from folderhash.models import HashResult, ScanSummary


class QuietFormatter:
    """A formatter that silences per-file output.

    Delegates to an inner :class:`ConsoleFormatter` for header and summary,
    but swallows per-file result and scan-error calls.
    """

    def __init__(self, inner: ConsoleFormatter | None = None) -> None:
        self._inner = inner or ConsoleFormatter()

    def print_header(self, root: Path, algorithm_names: list[str]) -> None:
        """Print the scan header (preserved in quiet mode)."""
        self._inner.print_header(root, algorithm_names)

    def print_result(self, result: HashResult) -> None:
        """Suppressed in quiet mode."""

    def print_scan_error(self, path: Path, reason: str) -> None:
        """Suppressed in quiet mode."""

    def print_summary(self, summary: ScanSummary) -> None:
        """Print the summary (preserved in quiet mode)."""
        self._inner.print_summary(summary)
