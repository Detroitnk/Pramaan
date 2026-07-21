"""CSV exporter for FolderHash CLI.

Produces RFC 4180 compliant CSV with one row per file. The header row
contains ``file``, ``size``, ``status``, and one column per algorithm.
"""

from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Sequence

from folderhash.exporters.base import BaseExporter
from folderhash.models import FileStatus, HashResult, ScanSummary


class CsvExporter(BaseExporter):
    """Export scan results as CSV."""

    @property
    def format_name(self) -> str:
        return "csv"

    @property
    def default_extension(self) -> str:
        return ".csv"

    def export(
        self,
        results: Sequence[HashResult],
        summary: ScanSummary,
        root: Path,
        algorithm_names: list[str],
    ) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf)

        # Header row
        header = ["file", "size", "status"] + algorithm_names
        writer.writerow(header)

        # Data rows
        for result in results:
            relative = result.record.relative_path.as_posix()
            size = result.record.size if result.record.size is not None else ""
            status = result.status.value
            digests = [
                result.digests.get(algo, "") for algo in algorithm_names
            ]
            writer.writerow([relative, size, status] + digests)

        return buf.getvalue()
