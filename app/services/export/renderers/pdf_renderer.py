"""PDF format renderer for the Export Engine v2.

Scalability strategy (Sprint 2)
-------------------------------
The renderer walks the pre-paginated ``PageBlock`` list and draws each
page's flowables into a ``Frame`` on a raw canvas. Only one page's
flowables are alive at any time, so memory is O(largest page), not
O(report). Overflow spills onto continuation pages — content is never
dropped.

Visual design (Sprint 3)
------------------------
Implements the approved reference document design natively in ReportLab:
PRAMAAN header band with logo, navy numbered section headings, label/value
overview table with the reference fills, KPI statistic strip, file cards
with navy banner + labeled zebra rows, italic sign-off, and a footer with
the generation timestamp and page number. All color/size tokens come from
app/services/export/design.py (extracted verbatim from the reference).

Hash rendering
--------------
Digests are split into fixed 64-character segments via ``chunk_digest``
and rendered one segment per monospace line. No characters are injected
into or removed from the digest.
"""

import os
import time
import tracemalloc
import logging
from pathlib import Path

from app.services.export.renderers.base import (
    BaseReportRenderer,
    ExportResult,
    ExportDiagnostics,
    PipelineType,
)
from app.services.export.models import ReportData
from app.services.export.contracts import ExportMetadata
from app.services.export.layout.blocks import (
    PageBlock,
    HeadingBlock,
    ParagraphBlock,
    SpacerBlock,
    FileCardBlock,
    TableBlock,
    KeyValueTableBlock,
    KpiStripBlock,
)
from app.services.export.layout.pagination import RenderingContext
from app.services.export.hashwrap import chunk_digest
from app.services.export import design
from folderhash.utils import format_size

logger = logging.getLogger(__name__)


def _memory_profiling_enabled() -> bool:
    """Whether to sample peak memory via tracemalloc during a render.

    Off by default: tracemalloc instruments every allocation, which on the
    PDF path (thousands of ReportLab flowables per report) multiplies render
    time several-fold. Profiling/benchmark runs opt in explicitly by setting
    ``PRAMAAN_EXPORT_MEMORY_PROFILE=1`` so production exports never pay the
    instrumentation cost. When disabled, ``peak_memory_mb`` is reported as
    0.0 (matching the DOCX renderer's telemetry).
    """
    return os.getenv("PRAMAAN_EXPORT_MEMORY_PROFILE", "0") == "1"


class PdfRenderer(BaseReportRenderer):
    """Renders layout blocks into a PDF file using ReportLab (incremental)."""

    RENDERER_VERSION = "3.0"

    @property
    def pipeline_type(self) -> PipelineType:
        return PipelineType.DOCUMENT

    def render(
        self,
        pages: list[PageBlock] | None,
        destination: Path,
        context: RenderingContext | None,
        data: ReportData,
        options: ExportMetadata,
    ) -> tuple[ExportResult, ExportDiagnostics]:
        assert pages is not None, "PdfRenderer requires a paginated block stream."
        assert context is not None, "PdfRenderer requires a RenderingContext."
        start_time = time.monotonic()
        profile_memory = _memory_profiling_enabled()
        if profile_memory:
            tracemalloc.start()
        warnings: list[str] = []
        self._card_counter = 0  # FILE NN numbering restarts per render

        try:
            from reportlab.pdfgen.canvas import Canvas
            from reportlab.platypus import Frame
        except ImportError as e:
            raise RuntimeError(f"Failed to import ReportLab dependency:\n{e}") from e

        destination.parent.mkdir(parents=True, exist_ok=True)

        page_w = context.page_size.width_pt
        page_h = context.page_size.height_pt
        m = context.margins
        frame_x = m.left_pt
        frame_w = context.content_width_pt
        # Header band is already reserved inside the context's top margin.
        frame_y = m.bottom_pt
        frame_h = context.content_height_pt

        styles = self._build_styles(context)

        import io
        buffer = io.BytesIO()

        canvas = Canvas(
            buffer,
            pagesize=(page_w, page_h),
            pageCompression=1,
        )
        canvas.setTitle("Pramaan Integrity Report")
        canvas.setCreator("Pramaan Export Engine v2")

        footer_line = design.footer_text(None)
        page_no = 0

        def begin_page() -> None:
            nonlocal page_no
            page_no += 1
            self._draw_page_furniture(
                canvas, context, page_w, page_h, footer_line, page_no
            )

        def end_page() -> None:
            canvas.showPage()

        hash_count = 0
        file_count = 0
        spill_pages = 0

        for page in pages:
            flowables = []
            for block in page.blocks:
                built, fc, hc = self._build_block(block, context, styles, frame_w)
                flowables.extend(built)
                file_count += fc
                hash_count += hc

            first_frame_of_page = True
            while flowables:
                begin_page()
                frame = Frame(
                    frame_x, frame_y, frame_w, frame_h,
                    leftPadding=0, rightPadding=0,
                    topPadding=0, bottomPadding=0,
                    showBoundary=0,
                )
                consumed_any = self._fill_frame(frame, flowables, canvas)
                if not consumed_any and flowables:
                    head = flowables[0]
                    parts = head.split(frame_w, frame_h)
                    if parts:
                        flowables = parts + flowables[1:]
                        canvas.showPage()
                        page_no -= 1  # frame unused; don't count the page
                        continue
                    raise ValueError(
                        "PDF rendering failed: a layout block exceeds a full "
                        "page and cannot be split. Refusing to drop forensic "
                        "content."
                    )
                end_page()
                if not first_frame_of_page:
                    spill_pages += 1
                first_frame_of_page = False

            if not page.blocks:
                begin_page()
                end_page()

        canvas.save()
        buffer.seek(0)
        
        # Write the initial PDF to disk so embed_manifest can read it
        destination.write_bytes(buffer.getvalue())

        if spill_pages:
            warnings.append(
                f"{spill_pages} continuation page(s) were added because "
                "wrapped content exceeded the estimated page budget."
            )

        if profile_memory:
            _, peak_bytes = tracemalloc.get_traced_memory()
            tracemalloc.stop()
        else:
            peak_bytes = 0

        file_size = destination.stat().st_size
        elapsed_ms = int((time.monotonic() - start_time) * 1000)

        result = ExportResult(
            success=True,
            file_path=destination,
            file_count=file_count,
            file_size_bytes=file_size,
            format_name="PDF",
        )

        diagnostics = ExportDiagnostics(
            duration_ms=elapsed_ms,
            peak_memory_mb=round(peak_bytes / (1024 * 1024), 2),
            pages_generated=page_no,
            renderer_version=self.RENDERER_VERSION,
            manifest_version="1.0",
            hash_count=hash_count,
            compression_ratio=1.0,
            warnings=warnings,
            errors=[],
            validation_result="Passed",
        )

        return result, diagnostics

    # ------------------------------------------------------------------
    # Page furniture: branded header + footer with page number
    # ------------------------------------------------------------------

    def _draw_page_furniture(
        self, canvas, context: RenderingContext,
        page_w: float, page_h: float, footer_line: str, page_no: int,
    ) -> None:
        from reportlab.lib.colors import HexColor

        navy = HexColor(f"#{design.NAVY}")
        gray = HexColor(f"#{design.FOOTER_GRAY}")
        border = HexColor(f"#{design.BORDER}")

        # -- Watermark: centered behind text on every page -----------------
        if context.branding_logo_path and Path(context.branding_logo_path).exists():
            try:
                canvas.saveState()
                canvas.setFillAlpha(design.WATERMARK_OPACITY)
                wm_size = min(page_w, page_h) * 0.55
                canvas.drawImage(
                    context.branding_logo_path,
                    (page_w - wm_size) / 2, (page_h - wm_size) / 2,
                    width=wm_size, height=wm_size,
                    preserveAspectRatio=True, mask="auto",
                )
                canvas.restoreState()
            except Exception:
                canvas.restoreState()

        # -- Header: centered logo + PRAMAAN wordmark (first page only) ----
        if page_no == 1:
            band_top = page_h - design.MARGIN_TOP
            brand_size = 30.0
            canvas.saveState()
            canvas.setFillColor(navy)
            canvas.setFont("Helvetica-Bold", brand_size)
            brand_w = canvas.stringWidth(design.BRAND_NAME, "Helvetica-Bold", brand_size)

            logo = context.branding_logo_path
            logo_size = 40.0
            gap = 10.0
            
            text_logo = context.text_logo_path
            final_brand_w = brand_w
            
            # Determine rendered dimensions from image aspect ratio if possible
            if text_logo and Path(text_logo).exists():
                try:
                    from reportlab.lib.utils import ImageReader
                    img = ImageReader(str(text_logo))
                    img_w, img_h = img.getSize()
                    # Increase branding until it has correct visual prominence (e.g. 1.5x font size)
                    target_h = brand_size * 1.5
                    final_brand_w = (img_w / img_h) * target_h
                except Exception:
                    pass

            total_w = (logo_size + gap + final_brand_w) if logo else final_brand_w
            x0 = (page_w - total_w) / 2
            text_y = band_top - 48.0

            if logo and Path(logo).exists():
                try:
                    canvas.drawImage(
                        str(logo), x0, text_y - 8.0,
                        width=logo_size, height=logo_size,
                        preserveAspectRatio=True, mask="auto",
                    )
                    
                    if text_logo and Path(text_logo).exists():
                        try:
                            canvas.drawImage(
                                str(text_logo), x0 + logo_size + gap, text_y - 8.0,
                                width=final_brand_w, height=brand_size * 1.5,
                                preserveAspectRatio=True, mask="auto",
                            )
                        except Exception:
                            canvas.drawString(x0 + logo_size + gap, text_y, design.BRAND_NAME)
                    else:
                        canvas.drawString(x0 + logo_size + gap, text_y, design.BRAND_NAME)
                except Exception:
                    canvas.drawCentredString(page_w / 2, text_y, design.BRAND_NAME)
            else:
                canvas.drawCentredString(page_w / 2, text_y, design.BRAND_NAME)

            # Hairline under the header band
            rule_y = page_h - design.MARGIN_TOP - design.HEADER_BAND + 16.0
            canvas.setStrokeColor(border)
            canvas.setLineWidth(0.5)
            canvas.line(context.margins.left_pt, rule_y,
                        page_w - context.margins.right_pt, rule_y)
            canvas.restoreState()

        # -- Footer: generated timestamp (center) + page number (right) ---
        canvas.saveState()
        canvas.setFillColor(gray)
        canvas.setFont("Helvetica", design.SIZE_FOOTER)
        canvas.drawCentredString(page_w / 2, design.FOOTER_BASELINE, footer_line)
        canvas.drawRightString(
            page_w - context.margins.right_pt, design.FOOTER_BASELINE,
            f"Page {page_no}",
        )
        canvas.restoreState()

    # ------------------------------------------------------------------
    # Styles
    # ------------------------------------------------------------------

    def _build_styles(self, context: RenderingContext) -> dict:
        from reportlab.lib.colors import HexColor
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER

        base = getSampleStyleSheet()

        def hx(v: str):
            return HexColor(f"#{v}")

        return {
            "h1": ParagraphStyle(
                "H1", parent=base["Heading2"], fontName="Helvetica-Bold",
                fontSize=design.SIZE_HEADING, leading=design.SIZE_HEADING + 2,
                spaceBefore=6, spaceAfter=4, textColor=hx(design.NAVY),
            ),
            "h2": ParagraphStyle(
                "H2", parent=base["Heading3"], fontName="Helvetica-Bold",
                fontSize=13, leading=15, spaceBefore=4, spaceAfter=3,
                textColor=hx(design.NAVY),
            ),
            "body": ParagraphStyle(
                "Body", parent=base["Normal"], fontSize=design.SIZE_BODY,
                leading=design.SIZE_BODY * 1.3, spaceAfter=4,
                textColor=hx(design.BODY),
            ),
            "body_center": ParagraphStyle(
                "BodyC", parent=base["Normal"], fontSize=design.SIZE_BODY,
                leading=design.SIZE_BODY * 1.3, alignment=TA_CENTER,
                textColor=hx(design.BODY),
            ),
            "muted": ParagraphStyle(
                "Muted", parent=base["Normal"], fontSize=design.SIZE_FOOTER,
                leading=10, textColor=hx(design.MUTED),
            ),
            "muted_center": ParagraphStyle(
                "MutedC", parent=base["Normal"], fontSize=design.SIZE_FOOTER,
                leading=10, alignment=TA_CENTER, textColor=hx(design.MUTED),
            ),
            "signoff": ParagraphStyle(
                "Signoff", parent=base["Normal"], fontName="Helvetica-Oblique",
                fontSize=design.SIZE_SIGNOFF, leading=design.SIZE_SIGNOFF * 1.35,
                textColor=hx(design.MUTED),
            ),
            "mono": ParagraphStyle(
                "Mono", parent=base["Normal"], fontName="Courier",
                fontSize=design.SIZE_HASH, leading=design.SIZE_HASH + 1.0,
                textColor=hx(design.INK),
            ),
            "ov_label": ParagraphStyle(
                "OvLabel", parent=base["Normal"], fontName="Helvetica-Bold",
                fontSize=design.SIZE_OVERVIEW, leading=design.SIZE_OVERVIEW + 3,
                textColor=hx(design.BODY),
            ),
            "ov_value": ParagraphStyle(
                "OvValue", parent=base["Normal"],
                fontSize=design.SIZE_OVERVIEW, leading=design.SIZE_OVERVIEW + 3,
                textColor=hx(design.INK_SOFT),
            ),
            "kpi_value": ParagraphStyle(
                "KpiValue", parent=base["Normal"], fontName="Helvetica-Bold",
                fontSize=design.SIZE_KPI_VALUE, leading=design.SIZE_KPI_VALUE + 2,
                alignment=TA_CENTER, textColor=hx(design.NAVY),
            ),
            "kpi_label": ParagraphStyle(
                "KpiLabel", parent=base["Normal"],
                fontSize=design.SIZE_KPI_LABEL, leading=design.SIZE_KPI_LABEL + 2,
                alignment=TA_CENTER, textColor=hx(design.MUTED),
            ),
            "card_eyebrow": ParagraphStyle(
                "CardEyebrow", parent=base["Normal"], fontName="Helvetica-Bold",
                fontSize=design.SIZE_CARD_EYEBROW,
                leading=design.SIZE_CARD_EYEBROW + 1,
                textColor=hx(design.NAVY_LIGHT),
            ),
            "card_filename": ParagraphStyle(
                "CardFilename", parent=base["Normal"], fontName="Helvetica-Bold",
                fontSize=design.SIZE_CARD_FILENAME,
                leading=design.SIZE_CARD_FILENAME + 1,
                textColor=hx(design.WHITE),
            ),
            "card_label": ParagraphStyle(
                "CardLabel", parent=base["Normal"], fontName="Helvetica-Bold",
                fontSize=design.SIZE_CARD_LABEL, leading=design.SIZE_CARD_LABEL + 1,
                textColor=hx(design.LABEL),
            ),
            "card_value": ParagraphStyle(
                "CardValue", parent=base["Normal"],
                fontSize=design.SIZE_CARD_VALUE, leading=design.SIZE_CARD_VALUE + 1,
                textColor=hx(design.INK),
            ),
        }

    # ------------------------------------------------------------------
    # Flowable construction
    # ------------------------------------------------------------------

    def _build_block(
        self, block, context: RenderingContext, styles: dict, frame_w: float
    ) -> tuple[list, int, int]:
        """Map one RenderableBlock to flowables.

        Returns:
            (flowables, file_card_count, hash_count)
        """
        from xml.sax.saxutils import escape
        from reportlab.platypus import Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.colors import HexColor

        def hx(v: str):
            return HexColor(f"#{v}")

        if isinstance(block, HeadingBlock):
            style = styles["h1"] if block.level <= 1 else styles["h2"]
            return [Paragraph(escape(block.text), style)], 0, 0

        if isinstance(block, ParagraphBlock):
            text = block.text
            if design.FORMAT_TOKEN in text:
                text = text.replace(design.FORMAT_TOKEN, "PDF")
            if block.style == "signoff":
                style = styles["signoff"]
            elif block.style == "muted":
                style = styles["muted_center"] if block.alignment == "center" else styles["muted"]
            elif block.style == "mono":
                style = styles["mono"]
            else:
                style = styles["body_center"] if block.alignment == "center" else styles["body"]
            return [Paragraph(escape(text), style)], 0, 0

        if isinstance(block, SpacerBlock):
            return [Spacer(1, block.height_pt)], 0, 0

        if isinstance(block, KeyValueTableBlock):
            label_w = design.OVERVIEW_LABEL_W
            data, style_cmds = [], [
                ("GRID", (0, 0), (-1, -1), 0.5, hx(design.BORDER)),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                ("BACKGROUND", (0, 0), (0, -1), hx(design.FILL_LABEL)),
            ]
            for i, (label, value) in enumerate(block.pairs):
                data.append([
                    Paragraph(escape(label), styles["ov_label"]),
                    Paragraph(escape(str(value)), styles["ov_value"]),
                ])
                if i % 2 == 0:
                    style_cmds.append(
                        ("BACKGROUND", (1, i), (1, i), hx(design.FILL_VALUE))
                    )
            tbl = Table(data, colWidths=[label_w, frame_w - label_w], splitByRow=1)
            tbl.setStyle(TableStyle(style_cmds))
            return [tbl], 0, 0

        if isinstance(block, KpiStripBlock):
            n = max(1, len(block.items))
            cells = []
            for value, caption in block.items:
                cells.append([
                    Paragraph(escape(value), styles["kpi_value"]),
                    Paragraph(escape(caption.upper()), styles["kpi_label"]),
                ])
            data = [cells]
            tbl = Table(data, colWidths=[frame_w / n] * n, splitByRow=0)
            tbl.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.5, hx(design.BORDER)),
                ("BACKGROUND", (0, 0), (-1, -1), hx(design.FILL_KPI)),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            return [tbl], 0, 0

        if isinstance(block, TableBlock):
            header_cells = [Paragraph(escape(h), styles["card_label"]) for h in block.headers]
            data = [header_cells] + [
                [Paragraph(escape(str(v)), styles["ov_value"]) for v in row]
                for row in block.rows
            ]
            col_widths = None
            if block.col_widths_cm:
                from reportlab.lib.units import cm
                col_widths = [w * cm for w in block.col_widths_cm]
            tbl = Table(data, colWidths=col_widths, repeatRows=1)
            tbl.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.5, hx(design.BORDER)),
                ("BACKGROUND", (0, 0), (-1, 0), hx(design.FILL_LABEL)),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            return [tbl], 0, 0

        if isinstance(block, FileCardBlock):
            self._card_counter = getattr(self, "_card_counter", 0) + 1
            return self._build_file_card(
                block, context, styles, frame_w, self._card_counter
            )

        logger.warning("PdfRenderer: unknown block type %s", type(block).__name__)
        return [], 0, 0

    def _build_file_card(
        self, block: FileCardBlock, context: RenderingContext,
        styles: dict, frame_w: float, index: int,
    ) -> tuple[list, int, int]:
        """Reference-style file card: navy banner row (FILE NN eyebrow +
        filename), then labeled zebra rows for path, size, and each hash."""
        from xml.sax.saxutils import escape
        from reportlab.platypus import Paragraph, Table, TableStyle
        from reportlab.lib.colors import HexColor

        def hx(v: str):
            return HexColor(f"#{v}")

        label_w = design.CARD_LABEL_W
        hash_count = 0

        # Banner (spans both columns)
        eyebrow_text = f"FILE {index:02d}"
        spaced = "&nbsp;".join(eyebrow_text)  # approximates letterspacing
        banner_content = [
            Paragraph(spaced, styles["card_eyebrow"]),
            Paragraph(escape(block.filename), styles["card_filename"]),
        ]

        rows: list[tuple[str, object]] = [
            ("Relative Path", Paragraph(escape(block.relative_path), styles["card_value"])),
            ("File Size", Paragraph(escape(format_size(block.size_bytes)), styles["card_value"])),
        ]
        for algo, digest in block.hashes.items():
            hash_count += 1
            segments = chunk_digest(digest)
            text = escape(segments[0])
            for seg in segments[1:]:
                text += f"<br/>{escape(seg)}"
            rows.append((algo, Paragraph(text, styles["mono"])))
        if block.error:
            rows.append(("Error", Paragraph(escape(block.error), styles["card_value"])))
        if block.status and block.status.upper() != "HASHED":
            rows.append(("Status", Paragraph(escape(block.status), styles["card_value"])))

        data = [[banner_content, ""]]
        for label, value in rows:
            data.append([
                Paragraph(escape(label).upper(), styles["card_label"]),
                value,
            ])

        style_cmds = [
            ("GRID", (0, 0), (-1, -1), 0.5, hx(design.BORDER)),
            ("SPAN", (0, 0), (1, 0)),
            ("BACKGROUND", (0, 0), (1, 0), hx(design.NAVY)),
            ("BACKGROUND", (0, 1), (0, -1), hx(design.FILL_CARD_LABEL)),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ]
        # zebra on value column: odd data rows F8FAFC, even white
        for i in range(1, len(data)):
            fill = design.FILL_CARD_ALT if i % 2 == 1 else design.WHITE
            style_cmds.append(("BACKGROUND", (1, i), (1, i), hx(fill)))

        # splitByRow=0 keeps the card atomic under Frame.addFromList: it
        # moves whole to the next frame instead of splitting mid-card.
        # (KeepTogether requires the BaseDocTemplate flow machinery and
        # reports a sentinel height inside raw frames.)
        card = Table(
            data, colWidths=[label_w, frame_w - label_w], splitByRow=0,
        )
        card.setStyle(TableStyle(style_cmds))
        return [card], 1, hash_count

    # ------------------------------------------------------------------
    # Frame filling
    # ------------------------------------------------------------------

    @staticmethod
    def _fill_frame(frame, flowables: list, canvas) -> bool:
        """Draw flowables into *frame* until full; consumed items are removed
        from the list in place.

        Returns:
            True if at least one flowable was consumed.
        """
        before = len(flowables)
        frame.addFromList(flowables, canvas)
        return len(flowables) < before

    # ------------------------------------------------------------------
    # Manifest embedding (unchanged behavior)
    # ------------------------------------------------------------------

    def embed_manifest(
        self,
        destination: Path,
        manifest_bytes: bytes,
    ) -> None:
        """Attach the manifest JSON as an embedded file in the PDF with AFRelationship."""
        try:
            import pikepdf
        except ImportError:
            raise RuntimeError("pikepdf is required for PDF manifest embedding")

        import io
        pdf_content = destination.read_bytes()
        pdf_buffer = io.BytesIO(pdf_content)

        with pikepdf.open(pdf_buffer) as pdf:
            manifest_stream = pikepdf.Stream(pdf, manifest_bytes)
            manifest_stream["/Type"] = pikepdf.Name("/EmbeddedFile")
            manifest_stream["/Subtype"] = pikepdf.Name("/application/json")

            filespec = pikepdf.Dictionary(
                Type=pikepdf.Name("/Filespec"),
                F=pikepdf.String("manifest.json"),
                UF=pikepdf.String("manifest.json"),
                Desc=pikepdf.String("Pramaan Cryptographic Manifest"),
                EF=pikepdf.Dictionary(F=manifest_stream),
                # PDF/A-3 Compliance: Associated File Relationship
                AFRelationship=pikepdf.Name("/Data"),
            )

            if "/Names" not in pdf.Root:
                pdf.Root["/Names"] = pikepdf.Dictionary()
            if "/EmbeddedFiles" not in pdf.Root["/Names"]:
                pdf.Root["/Names"]["/EmbeddedFiles"] = pikepdf.Dictionary()

            pdf.Root["/Names"]["/EmbeddedFiles"]["/Names"] = pikepdf.Array([
                pikepdf.String("manifest.json"),
                filespec,
            ])

            if "/AF" not in pdf.Root:
                pdf.Root["/AF"] = pikepdf.Array([filespec])
            else:
                pdf.Root["/AF"].append(filespec)

            with destination.open("wb") as out:
                pdf.save(out)
            logger.info("Successfully injected manifest into PDF with /AFRelationship Data.")
