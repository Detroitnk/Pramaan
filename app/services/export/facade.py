"""Export Facade — Integration layer for Export Engine v2.

This facade routes requests to the V2 export engine and ensures
strict decoupling between the UI dialogs and the underlying engine implementation.
"""
import logging
import os

from app.services.export.contracts import ExportRequest, ExportResult, ExportFormat
from app.services.export.engine import ExportService as V2ExportService
from app.services.export.mapper import ReportDataMapper
from app.services.export.resolver import resolve_export_records
from folderhash.manifest import ManifestGenerator

logger = logging.getLogger(__name__)

try:
    from app.diagnostics.instrumentation import instrument_diagnostic
except ImportError:
    def instrument_diagnostic(*args, **kwargs):
        def decorator(func):
            return func
        return decorator

class ExportFacade:
    """Routes export requests to the V2 engine."""

    def __init__(self):
        self._v2_engine = V2ExportService()

    @instrument_diagnostic("EXPORT", "facade_routing", measure_cpu=True)
    def export(self, request: ExportRequest) -> ExportResult:
        """Perform an export synchronously.
        
        Args:
            request: The fully specified UI export request.
            
        Returns:
            The standard ExportResult expected by the application.
        """
        logger.info("ExportFacade: Routing request to V2 Engine (Format: %s)", request.format.value)
        return self._execute_v2(request)



    def _execute_v2(self, request: ExportRequest) -> ExportResult:
        """Executes the V2 pipeline strictly following validation rules."""
        try:
            # 1. Resolve results (borrowing legacy logic for resolving what files to include)
            results = resolve_export_records(request)
            
            # 2. Generate cryptographic manifest strictly via original CLI generator
            generator = ManifestGenerator()
            manifest_dict = generator.generate_dict(
                results,
                root=request.session.folder,
                algorithm_names=list(request.session.algorithms),
                include_all_statuses=True,
            )
            
            # 3. Map to DTO
            report_data = ReportDataMapper.map_request(request, results, manifest_dict)
            
            # 4. Execute V2 Engine
            format_id = request.format.value.lower()
            result, diagnostics = self._v2_engine.export(report_data, request.metadata, request.destination, format_id)
            
            # 5. Adapt V2 Output back to Legacy expected signature
            return ExportResult(
                success=result.success,
                file_path=result.file_path,
                file_count=result.file_count,
                file_size_bytes=result.file_size_bytes,
                error=result.error,
                format_name=result.format_name,
                request=request
            )
            
        except Exception as exc:
            # Rule 3: Never automatically fall back to legacy. Log and return explicit error.
            logger.error("V2 Engine Failure: %s", exc, exc_info=True)
            return ExportResult(
                success=False,
                file_path=request.destination,
                error=f"V2 Engine Error: {str(exc)}",
                format_name=request.format.value.upper(),
                request=request
            )
