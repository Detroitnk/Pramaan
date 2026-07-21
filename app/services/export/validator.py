"""Validation layer for the Export Engine v2.

Ensures that the ReportData generated is structurally sound and forensically
valid before any rendering cycles begin.
"""
import logging
from typing import Any

from app.services.export.models import ReportData

logger = logging.getLogger(__name__)

class ReportValidationError(Exception):
    """Raised when ReportData fails pre-render validation."""
    pass

class ReportValidator:
    """Validates ReportData for integrity before layout and rendering."""
    
    @classmethod
    def validate(cls, data: ReportData) -> None:
        """Run all integrity checks on the report data.
        
        Args:
            data: The ReportData object built from the active session.
            
        Raises:
            ReportValidationError: If the data is invalid or inconsistent.
        """
        cls._check_session_id(data)
        cls._check_manifest_alignment(data)
        cls._check_algorithms(data)
        
        logger.info("ReportData pre-render validation passed (Session: %s, Files: %d)", 
                    data.session_id, len(data.file_records))

    @classmethod
    def _check_session_id(cls, data: ReportData) -> None:
        if not data.session_id:
            raise ReportValidationError("Missing session_id in ReportData")

    @classmethod
    def _check_algorithms(cls, data: ReportData) -> None:
        if not data.algorithms_used:
            raise ReportValidationError("No algorithms specified in ReportData")

    @classmethod
    def _check_manifest_alignment(cls, data: ReportData) -> None:
        """Ensure the manifest file count matches the visual records count.

        Forensic-completeness contract (Phase 1D): the manifest represents the
        complete acquisition attempt -- every discovered file appears in it,
        each carrying its ``status`` and a (possibly empty) ``hashes`` map. The
        report's File Integrity Ledger renders one card per ``file_record``, so
        the two counts must match 1:1 across **all** files, not just hashed
        ones. An unacquired file (e.g. ``ACCESS_DENIED``) is a valid forensic
        state present on both sides.

        A count mismatch now signals a genuine pipeline inconsistency (a file
        present in the render but absent from the manifest, or vice versa) --
        exactly the defect this check exists to catch.
        """
        manifest = data.manifest_dict
        if not manifest:
            raise ReportValidationError("Missing manifest_dict in ReportData")

        manifest_files = manifest.get("files", [])

        if len(data.file_records) != len(manifest_files):
            raise ReportValidationError(
                f"Manifest alignment failure: The visual report intends to show "
                f"{len(data.file_records)} files, but the embedded manifest "
                f"contains {len(manifest_files)} files. Integrity is compromised."
            )
