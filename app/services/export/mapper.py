"""Data translation layer for Export Engine v2.

Translates the mutable legacy ScanSession and ExportRequest into the
strict, immutable ReportData DTO required by the new engine pipeline.
"""
from datetime import datetime, timezone
from typing import Any

from folderhash.models import HashResult
from app.models.scan_session import ScanSession
from app.services.export.contracts import ExportRequest
from app.services.export.models import (
    ReportData,
    EvidenceRecord,
    ReportFileRecord,
    ReportScanSummary,
    ReportVerifySummary,
    ReportDuplicateSummary,
    ReportDuplicateGroup,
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
        
        scan_summary = None
        verify_summary = None
        
        if session.summary:
            errors = getattr(session.summary, "errors", 0)
            elapsed = getattr(session.summary, "elapsed_seconds", 0.0)
            
            # Check if this is a verification session
            if getattr(session, "session_type", "scan") == "verification":
                verify_summary = ReportVerifySummary(
                    total_files=getattr(session.summary, "total_files", 0),
                    verified_files=getattr(session.summary, "verified_files", 0),
                    modified_files=getattr(session.summary, "modified_files", 0),
                    missing_files=getattr(session.summary, "missing_files", 0),
                    added_files=getattr(session.summary, "added_files", 0),
                    errors=errors,
                    elapsed_seconds=elapsed,
                )
            else:
                files_discovered = getattr(session.summary, "files_discovered", 0)
                files_hashed = getattr(session.summary, "files_hashed", 0)
                files_skipped = getattr(session.summary, "files_skipped", 0)
                scan_summary = ReportScanSummary(
                    folders_scanned=getattr(session.summary, "folders_scanned", 0),
                    files_discovered=files_discovered,
                    files_hashed=files_hashed,
                    files_skipped=files_skipped,
                    errors=errors,
                    elapsed_seconds=elapsed,
                )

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
        
        # Populate Duplicate Analysis if requested
        from app.services.export.contracts import ExportSource
        duplicate_analysis = None
        if request.source in (ExportSource.DUPLICATE_ANALYSIS, ExportSource.SELECTED_DUPLICATE_GROUP):
            if session.duplicate_analysis:
                da = session.duplicate_analysis
                groups = []
                # If a specific group is requested, use it, else use all groups
                source_groups = [request.selected_group] if request.source is ExportSource.SELECTED_DUPLICATE_GROUP and request.selected_group else da.duplicate_groups
                for g in source_groups:
                    group_files = [
                        ReportFileRecord(
                            relative_path=f.record.relative_path.as_posix(),
                            absolute_path=str(f.record.path),
                            size_bytes=f.record.size,
                            status=getattr(f, "display_status", f.status.value),
                            hashes=dict(f.digests),
                            error=f.error
                        ) for f in g.files
                    ]
                    groups.append(ReportDuplicateGroup(
                        digest=g.digest,
                        algorithm=g.algorithm,
                        file_count=g.file_count,
                        total_size=g.total_size,
                        wasted_space=g.wasted_space,
                        files=group_files
                    ))
                duplicate_analysis = ReportDuplicateSummary(
                    duplicate_groups_count=da.duplicate_group_count,
                    duplicate_file_count=da.duplicate_file_count,
                    wasted_space=da.total_wasted_space,
                    primary_algorithm=da.primary_algorithm,
                    groups=groups
                )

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
            scan_summary=scan_summary,
            verification_summary=verify_summary,
            duplicate_analysis=duplicate_analysis,
        )
