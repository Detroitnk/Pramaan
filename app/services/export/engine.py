"""Core Orchestrator for the Export Engine v2.

This replaces the old ExportService. It wires together the Validator,
LayoutEngine, PaginationEngine, RendererRegistry, and IntegrityValidator.
"""
import json
from pathlib import Path

from app.services.export.models import ReportData
from app.services.export import design
from app.services.export.theme import LIGHT_THEME
from app.services.export.validator import ReportValidator
from app.services.export.layout.engine import LayoutEngine
from app.services.export.layout.pagination import (
    PaginationEngine, 
    RenderingContext, 
    PageDimensions, 
    MarginDefinitions
)
from app.services.export.renderers.registry import RendererRegistry
from app.services.export.renderers.pdf_renderer import PdfRenderer
from app.services.export.renderers.docx_renderer import DocxRenderer
from app.services.export.integrity import IntegrityValidator
from app.services.export.renderers.base import ExportResult, ExportDiagnostics

# Auto-register default renderers
RendererRegistry.register("pdf", PdfRenderer)
RendererRegistry.register("docx", DocxRenderer)

class ExportService:
    """Orchestrates the entire export pipeline."""
    
    def __init__(self):
        self.validator = ReportValidator()
        self.layout_engine = LayoutEngine()
        self.pagination_engine = PaginationEngine()
        
    def export(self, data: ReportData, destination: Path, format_id: str) -> tuple[ExportResult, ExportDiagnostics]:
        """Execute the export pipeline.
        
        Args:
            data: The fully populated ReportData immutable DTO.
            destination: The target output path.
            format_id: "pdf" or "docx".
            
        Returns:
            The ExportResult and Diagnostics telemetry.
        """
        # 1. Validation Layer
        self.validator.validate(data)
        
        # 2. Layout Layer (Data -> Abstract Blocks)
        blocks = self.layout_engine.build(data)
        
        # 3. Context & Pagination Layer (Blocks -> Physical Pages)
        logo = Path(__file__).resolve().parents[3] / "assets" / "branding" / "report_logo.png"
        text_logo = Path(__file__).resolve().parents[3] / "assets" / "branding" / "TextLogo.png"
        context = RenderingContext(
            theme=LIGHT_THEME,
            locale="en-US",
            # US Letter, narrow margins (0.45in sides, 0.75in top, 0.55in
            # bottom).  The header band is NOT globally reserved here — a
            # SpacerBlock is injected below so only Page 1 pays the cost.
            page_size=PageDimensions(width_pt=612.0, height_pt=792.0),
            margins=MarginDefinitions(
                top_pt=design.MARGIN_TOP, bottom_pt=design.MARGIN_BOTTOM,
                left_pt=design.MARGIN_LR, right_pt=design.MARGIN_LR,
            ),
            branding_logo_path=str(logo) if logo.exists() else None,
            text_logo_path=str(text_logo) if text_logo.exists() else None,
        )

        # Reserve the header band only on the first page by inserting a spacer
        # at the front of the block stream.  Pages 2+ get the full content
        # height without wasting space on an unused header zone.
        from app.services.export.layout.blocks import SpacerBlock
        blocks.insert(0, SpacerBlock(height_pt=int(design.HEADER_BAND)))

        pages = self.pagination_engine.paginate(blocks, context)
        
        # 4. Binary Rendering Layer
        renderer = RendererRegistry.get_renderer(format_id)
        result, diagnostics = renderer.render(pages, destination, context)
        
        # 5. Integrity Layer
        IntegrityValidator.assert_integrity(
            rendered_file_count=result.file_count,
            rendered_hash_count=diagnostics.hash_count,
            manifest_dict=data.manifest_dict
        )
        
        # 6. Secure Manifest Embedding
        manifest_bytes = json.dumps(data.manifest_dict, separators=(",", ":")).encode("utf-8")
        renderer.embed_manifest(destination, manifest_bytes)
        
        return result, diagnostics
