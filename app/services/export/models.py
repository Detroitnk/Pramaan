"""Core data models for the Export Engine v2.

These models decouple the renderers from the application state (ScanSession),
ensuring thread safety and perfect mockability.
"""
from dataclasses import dataclass, field
from typing import Any

@dataclass
class CaseDetails:
    """Mandatory case metadata collected in the Export Dialog.

    Single source of truth for all case-related metadata across the export
    pipeline (ExportDialog → ExportRequest → ReportDataMapper → ReportData →
    PDF/DOCX renderers).
    """
    identifier_type: str = ""        # e.g. "FIR" or "TIP"
    identifier_value: str = ""
    date: str = ""
    section: str = ""
    police_station: str = ""
    investigating_officer: str = ""

@dataclass
class EvidenceRecord:
    """Forensic metadata for a specific evidence item or acquisition."""
    evidence_number: str = ""
    case_number: str = ""
    examiner: str = ""
    collection_date: str = ""
    acquisition_date: str = ""
    location: str = ""
    chain_of_custody: list[str] = field(default_factory=list)
    evidence_tags: list[str] = field(default_factory=list)
    notes: str = ""
    reason: str = ""

@dataclass(frozen=True)
class ReportFileRecord:
    """Isolated file record containing sizes, statuses, and hashes."""
    relative_path: str
    absolute_path: str
    size_bytes: int | None
    status: str
    hashes: dict[str, str]
    error: str | None = None

@dataclass(frozen=True)
class ReportData:
    """The absolute source of truth for the export engine.

    Renderers consume this object to build layouts. They do NOT consume
    the active ScanSession.
    """
    # Versioning
    spec_version: str
    
    # Tool Metadata
    report_title: str
    tool_name: str
    tool_version: str
    generated_at_iso: str
    
    # Scan Boundaries
    case_folder: str
    session_id: str
    algorithms_used: list[str]
    scan_started_at: str
    scan_completed_at: str
    
    # Key Performance Indicators
    total_files_discovered: int
    total_files_hashed: int
    total_files_skipped: int
    total_errors: int
    elapsed_seconds: float
    
    # Data Collections
    evidence_records: list[EvidenceRecord]
    file_records: list[ReportFileRecord]
    
    # Cryptographic Baseline
    manifest_dict: dict[str, Any]

    # Case metadata (single source of truth; optional for non-case exports)
    case_details: CaseDetails | None = None
