"""Report exporters for FolderHash CLI.

Provides pluggable export formats (TXT, CSV, JSON, HTML) through the
:class:`~folderhash.exporters.base.BaseExporter` interface and the
:func:`build_default_exporter_registry` convenience factory.
"""

from folderhash.exporters.base import (
    BaseExporter,
    ExporterRegistry,
    build_default_exporter_registry,
)

__all__ = [
    "BaseExporter",
    "ExporterRegistry",
    "build_default_exporter_registry",
]
