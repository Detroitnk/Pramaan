"""Application orchestration for FolderHash CLI.

The :class:`Application` wires together the scanner, algorithm selector, hash
engine, and formatter. It owns control flow but delegates every concrete
responsibility to a single-purpose collaborator, so each piece stays testable
and replaceable.
"""

from __future__ import annotations

import time
from pathlib import Path

from folderhash.algorithms import HashRegistry, build_default_registry
from folderhash.config import DEFAULT_CHUNK_SIZE, EXIT_PARTIAL_ERRORS, EXIT_SUCCESS
from folderhash.formatter import ConsoleFormatter
from folderhash.hasher import HashEngine
from folderhash.models import FileRecord, FileStatus, ScanSummary
from folderhash.scanner import FolderScanner
from folderhash.selector import AlgorithmSelector


class Application:
    """Coordinates a single end-to-end scan-and-hash run."""

    def __init__(
        self,
        registry: HashRegistry | None = None,
        selector: AlgorithmSelector | None = None,
        formatter: ConsoleFormatter | None = None,
        chunk_size: int = DEFAULT_CHUNK_SIZE,
    ) -> None:
        """Initialize the application.

        Collaborators are injectable for testing; sensible defaults are used
        when omitted.
        """
        self._registry = registry or build_default_registry()
        self._selector = selector or AlgorithmSelector(self._registry)
        self._formatter = formatter or ConsoleFormatter()
        self._chunk_size = chunk_size

    def run(self, folder: Path) -> int:
        """Execute a full scan of ``folder`` and print results.

        Args:
            folder: Directory to scan (validity is checked by the scanner).

        Returns:
            An exit code: ``EXIT_SUCCESS`` when no files errored, otherwise
            ``EXIT_PARTIAL_ERRORS``.
        """
        summary = ScanSummary()
        scanner = FolderScanner(
            folder,
            on_error=lambda path, reason: self._handle_scan_error(
                path, reason, summary
            ),
        )
        algorithms = self._selector.select()
        engine = HashEngine(algorithms, chunk_size=self._chunk_size)

        self._formatter.print_header(scanner.root, engine.algorithm_names)
        started = time.perf_counter()
        for record in scanner.scan():
            self._process_record(record, engine, summary)
        summary.elapsed_seconds = time.perf_counter() - started
        summary.folders_scanned = scanner.folders_scanned

        self._formatter.print_summary(summary)
        return EXIT_SUCCESS if summary.errors == 0 else EXIT_PARTIAL_ERRORS

    def _process_record(
        self, record: FileRecord, engine: HashEngine, summary: ScanSummary
    ) -> None:
        """Hash one discovered file and update counters."""
        summary.files_discovered += 1
        result = engine.hash_file(record)
        self._formatter.print_result(result)
        if result.status is FileStatus.HASHED:
            summary.files_hashed += 1
        elif result.status is FileStatus.SKIPPED:
            summary.files_skipped += 1
        else:
            summary.errors += 1

    def _handle_scan_error(
        self, path: Path, reason: str, summary: ScanSummary
    ) -> None:
        """Report and count an error raised during traversal."""
        self._formatter.print_scan_error(path, reason)
        summary.errors += 1
