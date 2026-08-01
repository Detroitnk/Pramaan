"""TXT Export Renderer (V2)."""

import time
from pathlib import Path
from typing import Any

from folderhash.utils import format_duration, format_size

from app.services.export.contracts import ExportMetadata
from app.services.export.models import ReportData
from app.services.export.renderers.base import BaseReportRenderer, PipelineType, ExportResult, ExportDiagnostics
from app.services.export.layout.blocks import PageBlock
from app.services.export.layout.pagination import RenderingContext


class TxtRenderer(BaseReportRenderer):
    """Produces a readable forensic-style text report."""

    pipeline_type = PipelineType.DATA
    RENDERER_VERSION = "2.0.0"

    def render(
        self,
        pages: list[PageBlock] | None,
        destination: Path,
        context: RenderingContext | None,
        data: ReportData,
        options: ExportMetadata,
    ) -> tuple[ExportResult, ExportDiagnostics]:
        start_time = time.monotonic()
        sep = "=" * 72
        thin = "-" * 72
        lines: list[str] = []

        # Header
        lines.append(sep)
        lines.append("  Pramaan — Export Report")
        lines.append(sep)
        lines.append("")

        # Scan info
        lines.append(f"  Folder             : {data.case_folder}")
        lines.append(f"  Algorithms         : {', '.join(data.algorithms_used)}")
        lines.append(f"  Scan Started       : {data.scan_started_at}")
        if data.scan_completed_at:
            lines.append(f"  Scan Completed     : {data.scan_completed_at}")
        lines.append(f"  Export Generated   : {data.generated_at_iso}")
        lines.append(f"  Session ID         : {data.session_id}")

        # Scan Summary
        if data.scan_summary:
            s = data.scan_summary
            lines.append("")
            lines.append(thin)
            lines.append("  Scan Summary")
            lines.append(thin)
            lines.append(f"  Folders Scanned    : {s.folders_scanned}")
            lines.append(f"  Files Discovered   : {s.files_discovered}")
            lines.append(f"  Files Hashed       : {s.files_hashed}")
            lines.append(f"  Files Skipped      : {s.files_skipped}")
            lines.append(f"  Errors             : {s.errors}")
            lines.append(f"  Elapsed            : {format_duration(s.elapsed_seconds)}")

        # Verification Summary
        if data.verification_summary:
            v = data.verification_summary
            lines.append("")
            lines.append(thin)
            lines.append("  Verification Summary")
            lines.append(thin)
            lines.append(f"  Total Files        : {v.total_files}")
            lines.append(f"  Verified Files     : {v.verified_files}")
            lines.append(f"  Modified Files     : {v.modified_files}")
            lines.append(f"  Missing Files      : {v.missing_files}")
            lines.append(f"  Added Files        : {v.added_files}")
            lines.append(f"  Errors             : {v.errors}")
            lines.append(f"  Elapsed            : {format_duration(v.elapsed_seconds)}")

        # Duplicate Analysis
        if data.duplicate_analysis:
            da = data.duplicate_analysis
            lines.append("")
            lines.append(thin)
            lines.append("  Duplicate Analysis")
            lines.append(thin)
            lines.append(f"  Duplicate Groups   : {da.duplicate_groups_count}")
            lines.append(f"  Duplicate Files    : {da.duplicate_file_count}")
            lines.append(f"  Wasted Space       : {format_size(da.wasted_space)}")
            lines.append(f"  Algorithm          : {da.primary_algorithm}")

        lines.append("")
        lines.append(sep)
        lines.append(f"  File Results ({len(data.file_records):,} files)")
        lines.append(sep)
        lines.append("")

        # File results
        for r in data.file_records:
            rel = r.relative_path
            if r.status == "hashed":
                lines.append(f"  {rel}")
                if options.file_sizes and r.size_bytes is not None:
                    lines.append(f"    Size: {format_size(r.size_bytes)}")
                if options.absolute_paths:
                    lines.append(f"    Path: {r.absolute_path}")
                for algo, digest in r.hashes.items():
                    lines.append(f"    {algo}: {digest}")
            else:
                lines.append(f"  {rel}  [{r.status.upper()}]")
                if r.error and options.errors:
                    lines.append(f"    Reason: {r.error}")
            lines.append("")

        lines.append(sep)
        lines.append(f"  End of report — {len(data.file_records):,} files exported")
        lines.append(sep)
        lines.append("")

        content = "\n".join(lines) + "\n"
        
        try:
            destination.write_text(content, encoding="utf-8")
        except Exception as e:
            return ExportResult(
                success=False,
                file_path=destination,
                error=str(e),
                format_name="TXT"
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
            file_count=len(data.file_records),
            file_size_bytes=file_size,
            format_name="TXT"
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
