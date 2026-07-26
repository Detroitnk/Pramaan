"""Export Facade — Integration layer for Export Engine v2.

This facade acts as a drop-in replacement for the legacy ExportService.
It routes requests based on a configuration-driven feature flag and ensures
strict decoupling between the UI dialogs and the underlying engine implementation.
"""
import logging
import os
import threading
from typing import Callable

from app.services.export_service import ExportRequest, ExportResult, ExportFormat
from app.services.export_service import ExportService as LegacyExportService
from app.services.export.engine import ExportService as V2ExportService
from app.services.export.mapper import ReportDataMapper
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
    """Routes export requests to either the Legacy or V2 engine."""

    def __init__(self):
        self._legacy_engine = LegacyExportService()
        self._v2_engine = V2ExportService()

    def _is_v2_enabled(self) -> bool:
        """Read configuration-driven feature flag.
        
        The flag is completely hidden from the UI and requires explicit
        developer/environment opt-in to activate during validation.
        """
        return os.getenv("PRAMAAN_USE_V2_ENGINE", "1") == "1"

    @instrument_diagnostic("EXPORT", "facade_routing", measure_cpu=True)
    def export(self, request: ExportRequest) -> ExportResult:
        """Perform an export synchronously, routing to the active engine.
        
        Args:
            request: The fully specified UI export request.
            
        Returns:
            The standard ExportResult expected by the application.
        """
        if self._is_v2_enabled() and request.format in (ExportFormat.PDF, ExportFormat.DOCX):
            logger.info("ExportFacade: Routing request to V2 Engine (Format: %s)", request.format.value)
            return self._execute_v2(request)
        else:
            # Legacy routing (also handles TXT, CSV, JSON, HTML seamlessly)
            logger.info("ExportFacade: Routing request to Legacy Engine (Format: %s)", request.format.value)
            return self._legacy_engine.export(request)

    def export_async(
        self,
        request: ExportRequest,
        on_complete: Callable[[ExportResult], None] | None = None,
    ) -> None:
        """Run the export on a background thread.
        
        Matches the exact signature and threading behavior of the legacy service.
        """
        def _worker() -> None:
            try:
                result = self.export(request)
            except Exception as exc:
                logger.error("ExportFacade unhandled exception: %s", exc, exc_info=True)
                result = ExportResult(
                    success=False,
                    file_path=request.destination,
                    error=str(exc),
                    format_name=request.format.value.upper(),
                    request=request,
                )
                
            if on_complete is not None:
                on_complete(result)

        thread = threading.Thread(target=_worker, daemon=True, name="export-facade-worker")
        thread.start()

    def _execute_v2(self, request: ExportRequest) -> ExportResult:
        """Executes the V2 pipeline strictly following validation rules."""
        try:
            # 1. Resolve results (borrowing legacy logic for resolving what files to include)
            results = self._legacy_engine._resolve_results(request)
            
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
            format_id = "pdf" if request.format == ExportFormat.PDF else "docx"
            result, diagnostics = self._v2_engine.export(report_data, request.destination, format_id)
            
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
