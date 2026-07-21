"""Base Renderer interface for the Export Engine v2."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

from app.services.export.layout.blocks import PageBlock
from app.services.export.layout.pagination import RenderingContext


@dataclass(frozen=True)
class ExportResult:
    """Outcome of an export operation."""
    success: bool
    file_path: Path
    file_count: int = 0
    file_size_bytes: int = 0
    error: str | None = None
    format_name: str = ""


@dataclass(frozen=True)
class ExportDiagnostics:
    """Forensic and engineering telemetry emitted per export job."""
    duration_ms: int
    peak_memory_mb: float
    pages_generated: int
    renderer_version: str
    manifest_version: str
    hash_count: int
    compression_ratio: float
    warnings: list[str]
    errors: list[str]
    validation_result: str


class BaseReportRenderer(ABC):
    """Abstract base class that all format renderers must implement."""

    @abstractmethod
    def render(
        self,
        pages: list[PageBlock],
        destination: Path,
        context: RenderingContext,
    ) -> tuple[ExportResult, ExportDiagnostics]:
        """Render the layout blocks into a physical file format.
        
        Args:
            pages: Pre-calculated sequence of physical pages and blocks.
            destination: Path where the output binary should be written.
            context: The rendering context (theme, margins, locale).
            
        Returns:
            A tuple of (ExportResult, ExportDiagnostics).
        """
        pass

    @abstractmethod
    def embed_manifest(
        self,
        destination: Path,
        manifest_bytes: bytes,
    ) -> None:
        """Inject the raw manifest bytes securely into the final format.
        
        Args:
            destination: Path to the generated report file.
            manifest_bytes: The UTF-8 encoded JSON bytes.
        """
        pass
