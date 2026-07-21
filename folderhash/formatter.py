"""Terminal output formatting for FolderHash CLI.

The formatter is the only module that decides how results *look*. Keeping it
free of scanning/hashing logic means future output targets (CSV, JSON, HTML
reports) can be added as sibling formatters without touching the engine.

Formatting methods return strings rather than printing directly, so they are
straightforward to unit-test; a thin ``emit`` callback performs the actual
output.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from folderhash.config import SEPARATOR_WIDTH
from folderhash.models import FileStatus, HashResult, ScanSummary
from folderhash.utils import format_duration, format_size

#: Sink for a finished line of output (defaults to ``print``).
EmitFn = Callable[[str], None]


class ConsoleFormatter:
    """Renders scan progress and results to a text sink."""

    def __init__(self, emit: EmitFn = print) -> None:
        self._emit = emit
        self._separator = "-" * SEPARATOR_WIDTH

    def print_header(self, root: Path, algorithm_names: list[str]) -> None:
        """Print the scan header: target folder and selected algorithms."""
        self._emit("")
        self._emit(f"Folder: {root}")
        self._emit(f"Selected algorithms: {', '.join(algorithm_names)}")
        self._emit(self._separator)

    def print_result(self, result: HashResult) -> None:
        """Print one file's result block."""
        relative = result.record.relative_path.as_posix()
        if result.status is FileStatus.HASHED:
            self._emit(relative)
            self._emit(f"Size: {format_size(result.record.size)}")
            for name, digest in result.digests.items():
                self._emit(f"{name}: {digest}")
        else:
            self._emit(f"{relative}  [{result.status.value.upper()}]")
            self._emit(f"Reason: {result.error}")
        self._emit(self._separator)

    def print_scan_error(self, path: Path, reason: str) -> None:
        """Print an error encountered during traversal (not during hashing)."""
        self._emit(f"{path}  [SCAN ERROR]")
        self._emit(f"Reason: {reason}")
        self._emit(self._separator)

    def print_summary(self, summary: ScanSummary) -> None:
        """Print the final aggregate summary block."""
        self._emit("")
        self._emit("Summary")
        self._emit(self._separator)
        self._emit(f"Folders scanned    : {summary.folders_scanned}")
        self._emit(f"Files discovered   : {summary.files_discovered}")
        self._emit(f"Successfully hashed: {summary.files_hashed}")
        self._emit(f"Skipped            : {summary.files_skipped}")
        self._emit(f"Errors             : {summary.errors}")
        self._emit(f"Elapsed time       : {format_duration(summary.elapsed_seconds)}")
        self._emit(self._separator)
