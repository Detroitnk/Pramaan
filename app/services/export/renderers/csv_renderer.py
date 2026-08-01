"""CSV Renderer for the Export Engine v2."""

import csv
import io
import time
from pathlib import Path

from folderhash.utils import format_size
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


class CsvRenderer(BaseReportRenderer):
    """Generates a professional CSV with headers and metadata rows.

    This is a Data Pipeline renderer. It bypasses abstract layout and 
    physical pagination, streaming the immutable ReportData directly to disk.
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
        warnings: list[str] = []

        buf = io.StringIO()
        writer = csv.writer(buf)

        # 1. Header row
        header = ["File"]
        if options.relative_paths:
            header.append("Relative Path")
        if options.absolute_paths:
            header.append("Absolute Path")
        if options.file_sizes:
            header.append("Size (bytes)")
            header.append("Size")
        header.append("Status")
        
        algo_names = data.algorithms_used
        header.extend(algo_names)
        
        if options.errors:
            header.append("Error")
            
        writer.writerow(header)

        # 2. Data rows
        file_count = 0
        hash_count = 0

        for record in data.file_records:
            row: list[str] = [Path(record.relative_path).name]
            if options.relative_paths:
                row.append(record.relative_path)
            if options.absolute_paths:
                row.append(record.absolute_path)
            if options.file_sizes:
                size_str = str(record.size_bytes) if record.size_bytes is not None else ""
                size_fmt = format_size(record.size_bytes)
                row.append(size_str)
                row.append(size_fmt)
            row.append(record.status)
            for algo in algo_names:
                digest = record.hashes.get(algo, "")
                row.append(digest)
                if digest:
                    hash_count += 1
            if options.errors:
                row.append(record.error or "")
            writer.writerow(row)
            file_count += 1

        # 3. Write to disk
        try:
            # We encode CSV using utf-8-sig to include the BOM for Excel compatibility
            destination.write_text(buf.getvalue(), encoding="utf-8-sig")
        except Exception as e:
            return ExportResult(
                success=False,
                file_path=destination,
                error=f"Failed to write CSV: {e}",
                format_name="CSV"
            ), ExportDiagnostics(
                duration_ms=int((time.monotonic() - start_time) * 1000),
                peak_memory_mb=0.0,
                pages_generated=0,
                renderer_version=self.RENDERER_VERSION,
                manifest_version="2.0",
                hash_count=0,
                compression_ratio=1.0,
                warnings=warnings,
                errors=[str(e)],
                validation_result="Failed"
            )

        duration_ms = int((time.monotonic() - start_time) * 1000)
        
        result = ExportResult(
            success=True,
            file_path=destination,
            file_count=file_count,
            file_size_bytes=destination.stat().st_size,
            format_name="CSV"
        )
        
        diagnostics = ExportDiagnostics(
            duration_ms=duration_ms,
            peak_memory_mb=0.0,  # Telemetry isn't strictly necessary for streaming formats unless profiled
            pages_generated=0,
            renderer_version=self.RENDERER_VERSION,
            manifest_version="2.0",
            hash_count=hash_count,
            compression_ratio=1.0,
            warnings=warnings,
            errors=[],
            validation_result="Skipped"
        )

        return result, diagnostics

    def embed_manifest(self, destination: Path, manifest_bytes: bytes) -> None:
        """CSV files do not support embedded payloads.
        
        Since this is a flat-file format, cryptographic integrity must rely 
        on sidecar files (e.g. filename.csv.manifest.json) or be skipped entirely.
        For now, this operation is a no-op.
        """
        pass
