"""Plain-text exporter for FolderHash CLI.

Produces output that mirrors the console format, suitable for log files and
simple archival.
"""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

from folderhash.config import SEPARATOR_WIDTH
from folderhash.exporters.base import BaseExporter
from folderhash.models import FileStatus, HashResult, ScanSummary
from folderhash.utils import format_duration, format_size


class TxtExporter(BaseExporter):
    """Export scan results as plain text."""

    @property
    def format_name(self) -> str:
        return "txt"

    @property
    def default_extension(self) -> str:
        return ".txt"

    def export(
        self,
        results: Sequence[HashResult],
        summary: ScanSummary,
        root: Path,
        algorithm_names: list[str],
    ) -> str:
        separator = "-" * SEPARATOR_WIDTH
        lines: list[str] = []

        # Header
        lines.append(f"Folder: {root}")
        lines.append(f"Selected algorithms: {', '.join(algorithm_names)}")
        lines.append(separator)

        # Per-file results
        for result in results:
            relative = result.record.relative_path.as_posix()
            if result.status is FileStatus.HASHED:
                lines.append(relative)
                lines.append(f"Size: {format_size(result.record.size)}")
                for name, digest in result.digests.items():
                    lines.append(f"{name}: {digest}")
            else:
                lines.append(f"{relative}  [{result.status.value.upper()}]")
                lines.append(f"Reason: {result.error}")
            lines.append(separator)

        # Summary
        lines.append("")
        lines.append("Summary")
        lines.append(separator)
        lines.append(f"Folders scanned    : {summary.folders_scanned}")
        lines.append(f"Files discovered   : {summary.files_discovered}")
        lines.append(f"Successfully hashed: {summary.files_hashed}")
        lines.append(f"Skipped            : {summary.files_skipped}")
        lines.append(f"Errors             : {summary.errors}")
        lines.append(f"Elapsed time       : {format_duration(summary.elapsed_seconds)}")
        lines.append(separator)

        return "\n".join(lines) + "\n"
