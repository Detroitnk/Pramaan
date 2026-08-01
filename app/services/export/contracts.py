"""
Public boundary API contracts for the Export Subsystem.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from folderhash.models import HashResult

from app.models.duplicates import DuplicateGroup
from app.models.scan_session import ScanSession
from app.services.export.models import CaseDetails


class ExportSource(Enum):
    """What data to include in the export."""

    ENTIRE_SCAN = "entire_scan"
    DUPLICATE_ANALYSIS = "duplicate_analysis"
    SELECTED_FILES = "selected_files"
    SELECTED_DUPLICATE_GROUP = "selected_duplicate_group"
    FILTERED_RESULTS = "filtered_results"


class ExportFormat(Enum):
    """Output file format."""

    TXT = "txt"
    CSV = "csv"
    JSON = "json"
    HTML = "html"
    MANIFEST = "manifest"
    PDF = "pdf"
    DOCX = "docx"


@dataclass
class ExportMetadata:
    """Flags controlling which metadata sections to include.

    All default to ``True`` for a comprehensive export.
    """

    scan_info: bool = True
    algorithms: bool = True
    timestamps: bool = True
    duplicate_summary: bool = True
    file_sizes: bool = True
    relative_paths: bool = True
    absolute_paths: bool = True
    errors: bool = True
    warnings: bool = True


@dataclass
class ExportRequest:
    """Everything the export service needs to perform an export.

    Built by the UI dialog and handed to the export engine.
    """

    session: ScanSession
    source: ExportSource
    format: ExportFormat
    metadata: ExportMetadata
    destination: Path

    # Optional: only used for SELECTED_FILES / SELECTED_DUPLICATE_GROUP
    selected_results: list[HashResult] = field(default_factory=list)
    selected_group: DuplicateGroup | None = None

    # Optional: author name embedded in generated manifests/reports (SET-003).
    author: str = ""

    # Optional: mandatory case metadata (single source of truth).
    case_details: CaseDetails | None = None


@dataclass(frozen=True)
class ExportResult:
    """Outcome of an export operation."""

    success: bool
    file_path: Path
    file_count: int = 0
    file_size_bytes: int = 0
    error: str | None = None
    format_name: str = ""
    request: ExportRequest | None = None
