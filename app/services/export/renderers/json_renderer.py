"""JSON Renderer for the Export Engine v2."""

import json
import time
from pathlib import Path
from typing import Any

from folderhash.utils import format_size, format_duration
from app.services.export.models import ReportData
from app.services.export.contracts import ExportMetadata
from app.services.export.layout.blocks import PageBlock
from app.services.export.layout.pagination import RenderingContext
from app.services.export.renderers.base import (
    BaseReportRenderer,
    ExportResult,
    ExportDiagnostics,
    PipelineType,
)


class JsonRenderer(BaseReportRenderer):
    """Generates a JSON file mirroring the legacy schema.

    This is a Data Pipeline renderer. It translates the immutable
    ReportData directly into a Python dict and serializes it.
    """

    RENDERER_VERSION = "2.0"

    @property
    def pipeline_type(self) -> PipelineType:
        return PipelineType.DATA

    def render(
        self,
        pages: list[PageBlock] | None,
        destination: Path,
        context: RenderingContext | None,
        data: ReportData,
        options: ExportMetadata,
    ) -> tuple[ExportResult, ExportDiagnostics]:
        start_time = time.monotonic()
        
        # 1. Build Scan Object
        scan_obj: dict[str, Any] = {
            "folder": data.case_folder,
            "session_id": data.session_id,
            "algorithms": data.algorithms_used,
            "started_at": data.scan_started_at,
            "completed_at": data.scan_completed_at,
            "exported_at": data.generated_at_iso,
        }
        
        if data.scan_summary:
            ss = data.scan_summary
            scan_obj["scan_summary"] = {
                "folders_scanned": ss.folders_scanned,
                "files_discovered": ss.files_discovered,
                "files_hashed": ss.files_hashed,
                "files_skipped": ss.files_skipped,
                "errors": ss.errors,
                "elapsed_seconds": ss.elapsed_seconds,
                "elapsed_display": format_duration(ss.elapsed_seconds),
            }
        
        if data.verification_summary:
            vs = data.verification_summary
            scan_obj["verify_summary"] = {
                "total_files": vs.total_files,
                "verified_files": vs.verified_files,
                "modified_files": vs.modified_files,
                "missing_files": vs.missing_files,
                "added_files": vs.added_files,
                "errors": vs.errors,
                "elapsed_seconds": vs.elapsed_seconds,
                "elapsed_display": format_duration(vs.elapsed_seconds),
            }
            
        if data.duplicate_analysis:
            da = data.duplicate_analysis
            scan_obj["duplicate_analysis"] = {
                "duplicate_groups": da.duplicate_groups_count,
                "duplicate_files": da.duplicate_file_count,
                "wasted_space": da.wasted_space,
                "wasted_space_display": format_size(da.wasted_space),
                "primary_algorithm": da.primary_algorithm,
            }

        # 2. Build Files List
        files_list = []
        for r in data.file_records:
            f_dict = {
                "file": r.relative_path,
                "absolute_path": r.absolute_path,
                "size": r.size_bytes,
                "size_display": format_size(r.size_bytes) if r.size_bytes is not None else "unknown",
                "status": r.status,
            }
            if r.hashes or r.status == "hashed":
                f_dict["hashes"] = r.hashes
            if r.error is not None:
                f_dict["error"] = r.error
            files_list.append(f_dict)
            
        # 3. Assemble Root Document
        doc: dict[str, Any] = {
            "tool": data.tool_name,
            "export_version": data.spec_version,
            "generated_at": data.generated_at_iso,
            "scan": scan_obj,
            "export_format": "json",
            "file_count": len(files_list),
            "files": files_list,
        }
        
        # 4. Conditionally add duplicate_groups
        if data.duplicate_analysis:
            groups_list = []
            for g in data.duplicate_analysis.groups:
                g_files = []
                for f in g.files:
                    g_files.append({
                        "path": f.relative_path,
                        "absolute_path": f.absolute_path,
                        "size": f.size_bytes,
                    })
                groups_list.append({
                    "digest": g.digest,
                    "algorithm": g.algorithm,
                    "file_count": g.file_count,
                    "total_size": g.total_size,
                    "total_size_display": format_size(g.total_size),
                    "wasted_space": g.wasted_space,
                    "wasted_space_display": format_size(g.wasted_space),
                    "files": g_files,
                })
            doc["duplicate_groups"] = groups_list
            
        # 5. Write to disk
        try:
            json_str = json.dumps(doc, indent=2, ensure_ascii=False)
            destination.write_text(json_str, encoding="utf-8")
        except Exception as e:
            return ExportResult(
                success=False,
                file_path=destination,
                error=str(e),
                format_name="JSON"
            ), ExportDiagnostics(
                duration_ms=int((time.monotonic() - start_time) * 1000),
                peak_memory_mb=0.0,
                pages_generated=0,
                renderer_version=self.RENDERER_VERSION,
                manifest_version=data.spec_version,
                hash_count=0,
                compression_ratio=1.0,
                warnings=[],
                errors=[str(e)],
                validation_result="Failed"
            )

        duration = int((time.monotonic() - start_time) * 1000)
        hash_count = sum(len(f.hashes) for f in data.file_records)
        file_size = destination.stat().st_size if destination.exists() else 0
        
        result = ExportResult(
            success=True,
            file_path=destination,
            file_count=len(files_list),
            file_size_bytes=file_size,
            format_name="JSON"
        )
        
        diagnostics = ExportDiagnostics(
            duration_ms=duration,
            peak_memory_mb=0.0,
            pages_generated=0,
            renderer_version=self.RENDERER_VERSION,
            manifest_version=data.spec_version,
            hash_count=hash_count,
            compression_ratio=1.0,
            warnings=[],
            errors=[],
            validation_result="Success"
        )
        
        return result, diagnostics
        
    def embed_manifest(self, destination: Path, manifest_bytes: bytes) -> None:
        """Data formats do not support embedded physical manifests."""
        pass
