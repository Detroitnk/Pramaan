"""Abstract exporter interface and format registry for FolderHash CLI.

Every concrete exporter inherits from :class:`BaseExporter` and registers
itself through :class:`ExporterRegistry`.  The registry resolves format names
(``"json"``, ``"csv"``, …) to exporter instances so the CLI layer never
hard-codes format knowledge.
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Sequence

from folderhash.models import HashResult, ScanSummary


class BaseExporter(ABC):
    """Interface that every output-format exporter must implement."""

    @property
    @abstractmethod
    def format_name(self) -> str:
        """Short lowercase identifier, e.g. ``"json"``."""
        ...

    @property
    @abstractmethod
    def default_extension(self) -> str:
        """File extension including the dot, e.g. ``".json"``."""
        ...

    @abstractmethod
    def export(
        self,
        results: Sequence[HashResult],
        summary: ScanSummary,
        root: Path,
        algorithm_names: list[str],
    ) -> str:
        """Render the full export content as a string.

        Args:
            results: The hash results to export.
            summary: Aggregate scan statistics.
            root: The scanned directory root.
            algorithm_names: Ordered list of algorithm display names.

        Returns:
            The formatted content ready to be written to a file.
        """
        ...

    def export_to_file(
        self,
        results: Sequence[HashResult],
        summary: ScanSummary,
        root: Path,
        algorithm_names: list[str],
        output_path: Path,
    ) -> None:
        """Write export content to *output_path*.

        Creates parent directories if they do not exist.
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)
        content = self.export(results, summary, root, algorithm_names)
        output_path.write_text(content, encoding="utf-8")


class ExporterRegistry:
    """Maps format names to exporter instances."""

    def __init__(self) -> None:
        self._exporters: dict[str, BaseExporter] = {}

    def register(self, exporter: BaseExporter) -> None:
        """Register an exporter under its :attr:`format_name`."""
        key = exporter.format_name.lower()
        if key in self._exporters:
            raise ValueError(f"Exporter already registered: {key}")
        self._exporters[key] = exporter

    def get(self, format_name: str) -> BaseExporter:
        """Return the exporter for *format_name*.

        Raises:
            KeyError: If no exporter is registered for that format.
        """
        key = format_name.lower()
        if key not in self._exporters:
            raise KeyError(
                f"Unknown export format: '{format_name}'. "
                f"Available: {', '.join(sorted(self._exporters))}"
            )
        return self._exporters[key]

    @property
    def available_formats(self) -> list[str]:
        """Sorted list of registered format names."""
        return sorted(self._exporters)


def build_default_exporter_registry() -> ExporterRegistry:
    """Create a registry pre-loaded with all built-in exporters."""
    # Import here to avoid circular imports; each exporter module is small.
    from folderhash.exporters.csv_exporter import CsvExporter
    from folderhash.exporters.html_exporter import HtmlExporter
    from folderhash.exporters.json_exporter import JsonExporter
    from folderhash.exporters.txt_exporter import TxtExporter

    registry = ExporterRegistry()
    registry.register(TxtExporter())
    registry.register(CsvExporter())
    registry.register(JsonExporter())
    registry.register(HtmlExporter())
    return registry
