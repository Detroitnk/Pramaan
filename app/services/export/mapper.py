"""Data translation layer for Export Engine v2.

Translates the mutable legacy ScanSession and ExportRequest into the
strict, immutable ReportData DTO required by the new engine pipeline.
"""
from datetime import datetime, timezone
from typing import Any

from folderhash.models import HashResult
from app.models.scan_session import ScanSession
from app.services.export_service import ExportRequest
from app.services.export.models import (
    ReportData,
    EvidenceRecord,
    ReportFileRecord,
)

class ReportDataMapper:
    """Translates legacy session objects into v2 immutable DTOs."""

    @classmethod
    def map_request(cls, request: ExportRequest, results: list[HashResult], manifest_dict: dict[str, Any]) -> ReportData:
        """Construct the immutable ReportData object from the export request.
        
        Args:
            request: The user's requested export parameters.
            results: The resolved list of HashResult objects to export.
            manifest_dict: The underlying cryptographic manifest JSON dictionary.
            
        Returns:
            A strictly typed ReportData object for the v2 engine.
        """
        session: ScanSession = request.session
        
        # Determine base metrics
        files_discovered = 0
        files_hashed = 0
        files_skipped = 0
        errors = 0
        elapsed = 0.0
        
        if session.summary:
            files_discovered = getattr(session.summary, "files_discovered", 0)
            files_hashed = getattr(session.summary, "files_hashed", 0)
            files_skipped = getattr(session.summary, "files_skipped", 0)
            errors = getattr(session.summary, "errors", 0)
            elapsed = getattr(session.summary, "elapsed_seconds", 0.0)

        # Build isolated file records
        file_records: list[ReportFileRecord] = []
        for r in results:
            file_records.append(
                ReportFileRecord(
                    relative_path=r.record.relative_path.as_posix(),
                    absolute_path=str(r.record.path),
                    size_bytes=r.record.size,
                    status=getattr(r, "display_status", r.status.value),
                    hashes=dict(r.digests),
                    error=r.error
                )
            )
            
        # Optional: Evidence mapping (If the application ever supports it natively,
        # we pull it here. For now, we supply an empty record).
        evidence = [EvidenceRecord(
            case_number="Not Specified",
            collection_date=session.started_at or "",
            acquisition_date=session.completed_at or "",
        )]

        return ReportData(
            spec_version="1.0",
            report_title="Pramaan Integrity Report",
            tool_name="Pramaan",
            tool_version="2.0",
            generated_at_iso=datetime.now(timezone.utc).isoformat(),
            case_folder=session.folder,
            session_id=session.session_id,
            algorithms_used=list(session.algorithms),
            scan_started_at=session.started_at or "",
            scan_completed_at=session.completed_at or "",
            total_files_discovered=files_discovered,
            total_files_hashed=files_hashed,
            total_files_skipped=files_skipped,
            total_errors=errors,
            elapsed_seconds=elapsed,
            evidence_records=evidence,
            file_records=file_records,
            manifest_dict=manifest_dict,
            case_details=request.case_details,
        )
