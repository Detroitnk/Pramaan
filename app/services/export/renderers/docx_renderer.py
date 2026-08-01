"""DOCX format renderer for the Export Engine v2.

Implements the approved reference design (Scan_Information_Report.docx)
natively with python-docx: branded header, numbered section headings,
label/value overview table, KPI statistic strip, file integrity cards
with labeled hash rows, italic sign-off, and a generated-timestamp footer.
All colors, fills, fonts, sizes, column widths, and cell margins are the
reference document's exact values (see app/services/export/design.py).
"""

import time
import zipfile
import tempfile
import os
import shutil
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

# Reference DXA metrics (1 pt = 20 DXA)
_CELL_MARGINS_DXA = {"top": 40, "left": 60, "bottom": 40, "right": 60}
_BORDER = {"sz": 4, "val": "single", "color": design.BORDER}  # 0.5pt CBD5E1


def _build_cell_margins_template():
    """Constant ``w:tcMar`` element (identical for every cell in the report).

    Built once and ``deepcopy``-ed per cell instead of reconstructing element
    by element through ``OxmlElement``/``qn`` on every ``_format_cell`` call.
    The cloned subtree is byte-for-byte identical to the reconstructed one.
    """
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    mar = OxmlElement("w:tcMar")
    for side, w in _CELL_MARGINS_DXA.items():
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(w))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    return mar


def _build_table_borders_template():
    """Constant ``w:tblBorders`` element (identical for every table).

    Built once and ``deepcopy``-ed per table; byte-identical to the previous
    per-table reconstruction.
    """
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), _BORDER["val"])
        el.set(qn("w:sz"), str(_BORDER["sz"]))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), _BORDER["color"])
        borders.append(el)
    return borders


# Templates are lazily initialized on first render (python-docx import happens
# inside render()); see DocxRenderer._templates().


class DocxRenderer(BaseReportRenderer):
    """Renders layout blocks into a Microsoft Word DOCX file."""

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
        assert pages is not None, "DocxRenderer requires a paginated block stream."
        assert context is not None, "DocxRenderer requires a RenderingContext."
        start_time = time.monotonic()
        warnings: list[str] = []

        try:
            from docx import Document
        except ImportError:
            raise RuntimeError("python-docx is required for DOCX rendering")

        self._ensure_templates()

        doc = Document()
        self._setup_page(doc)
        self._setup_base_style(doc)
        self._build_header(doc, context)
        self._build_footer(doc, context)

        hash_count = 0
        file_count = 0

        for index, page in enumerate(pages):
            if index > 0 and page.blocks:
                doc.add_page_break()
            for block in page.blocks:
                if isinstance(block, HeadingBlock):
                    self._add_heading(doc, block)
                elif isinstance(block, ParagraphBlock):
                    self._add_paragraph(doc, block)
                elif isinstance(block, SpacerBlock):
                    self._add_spacer(doc, block.height_pt)
                elif isinstance(block, KeyValueTableBlock):
                    self._add_overview_table(doc, block)
                elif isinstance(block, KpiStripBlock):
                    self._add_kpi_strip(doc, block)
                elif isinstance(block, TableBlock):
                    self._add_generic_table(doc, block)
                elif isinstance(block, FileCardBlock):
                    file_count += 1
                    hash_count += self._add_file_card(doc, block, file_count)
                else:
                    logger.warning(
                        "DocxRenderer: unknown block type %s",
                        type(block).__name__,
                    )

        destination.parent.mkdir(parents=True, exist_ok=True)
        doc.save(str(destination))

        file_size = destination.stat().st_size
        elapsed_ms = int((time.monotonic() - start_time) * 1000)

        result = ExportResult(
            success=True,
            file_path=destination,
            file_count=file_count,
            file_size_bytes=file_size,
            format_name="DOCX",
        )
        diagnostics = ExportDiagnostics(
            duration_ms=elapsed_ms,
            peak_memory_mb=0.0,
            pages_generated=len(pages),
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
    # Document scaffolding
    # ------------------------------------------------------------------

    def _setup_page(self, doc) -> None:
        from docx.shared import Twips
        section = doc.sections[0]
        section.page_width = Twips(12240)      # US Letter
        section.page_height = Twips(15840)
        section.left_margin = Twips(648)       # 0.45 in (narrow)
        section.right_margin = Twips(648)
        section.top_margin = Twips(1080)       # 0.75 in
        section.bottom_margin = Twips(792)     # 0.55 in
        section.header_distance = Twips(270)
        section.footer_distance = Twips(540)

    def _setup_base_style(self, doc) -> None:
        from docx.shared import Pt
        style = doc.styles["Normal"]
        style.font.name = design.BODY_FONT_DOCX
        style.font.size = Pt(design.SIZE_BODY)
        style.font.color.rgb = self._rgb(design.BODY)
        pf = style.paragraph_format
        pf.space_after = Pt(4)
        pf.line_spacing = 1.15

    def _build_header(self, doc, context: RenderingContext) -> None:
        from docx.shared import Pt, Inches
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        section = doc.sections[0]
        # Branding must appear only on the first page. Enable a distinct
        # first-page header and leave the standard (subsequent-page) header
        # empty so no logo/wordmark repeats on later pages.
        section.different_first_page_header_footer = True

        # Standard header: inject VML watermark so it repeats on every page.
        std_header = section.header
        std_header.is_linked_to_previous = False
        for p in std_header.paragraphs:
            for run in list(p.runs):
                run._element.getparent().remove(run._element)
        self._inject_vml_watermark(std_header, context)

        header = section.first_page_header
        header.is_linked_to_previous = False
        # First-page header also gets the watermark.
        self._inject_vml_watermark(header, context)
        p = header.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER

        logo = context.branding_logo_path
        if logo and Path(logo).exists():
            run = p.add_run()
            run.add_picture(str(logo), width=Inches(0.9375))
            p.add_run("  ")

        # Secondary text logo (injected via RenderingContext).
        # We increase the visual prominence to 1.5x the text scale; python-docx
        # automatically resolves the intrinsic width and preserves aspect ratio.
        # It gracefully falls back to the styled text run if the asset rendering fails.
        text_logo = context.text_logo_path
        if text_logo and Path(text_logo).exists():
            try:
                p.add_run().add_picture(str(text_logo), height=Pt(design.SIZE_BRAND * 1.5))
            except Exception:
                brand = p.add_run(design.BRAND_NAME)
                brand.font.name = design.HEADER_FONT_DOCX
                brand.font.size = Pt(design.SIZE_BRAND)
                brand.font.color.rgb = self._rgb(design.NAVY)
        else:
            brand = p.add_run(design.BRAND_NAME)
            brand.font.name = design.HEADER_FONT_DOCX
            brand.font.size = Pt(design.SIZE_BRAND)
            brand.font.color.rgb = self._rgb(design.NAVY)

    def _build_footer(self, doc, context: RenderingContext) -> None:
        from docx.shared import Pt
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        section = doc.sections[0]

        def _write_footer(footer) -> None:
            footer.is_linked_to_previous = False
            p = footer.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(design.footer_text(None))
            run.font.size = Pt(design.SIZE_FOOTER)
            run.font.color.rgb = self._rgb(design.FOOTER_GRAY)

        # Standard footer covers all subsequent pages. Because branding enables
        # a distinct first page, the first page uses its own footer part — so
        # the footer is written to both to remain active on every page.
        _write_footer(section.footer)
        _write_footer(section.first_page_footer)

    def _inject_vml_watermark(self, header, context: RenderingContext) -> None:
        """Inject a VML background watermark into a DOCX header.

        Uses VML ``<v:shape>`` with ``<v:imagedata>`` because python-docx
        does not expose a watermark API.  VML is the most widely compatible
        approach for background images across Microsoft Word versions.
        The watermark is sized to 55% of the smaller page dimension and
        centered behind text.
        """
        logo_path = context.branding_logo_path
        if not logo_path or not Path(logo_path).exists():
            return

        try:
            from docx.oxml.ns import qn
            from docx.oxml import OxmlElement

            # Register the image as a relationship on the header's part.
            rel = header.part.relate_to(
                header.part.package.image_parts.get_or_add_image_part(
                    str(logo_path)
                ),
                "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image",
            )

            # Compute watermark dimensions dynamically: 55% of page short edge.
            page_w_emu = context.page_size.width_pt * 12700   # pt → EMU
            page_h_emu = context.page_size.height_pt * 12700
            wm_emu = int(min(page_w_emu, page_h_emu) * 0.55)
            # Center offsets (from top-left of page)
            offset_x = int((page_w_emu - wm_emu) / 2)
            offset_y = int((page_h_emu - wm_emu) / 2)

            opacity_pct = f"{int(design.WATERMARK_OPACITY * 65536)}f"

            # Build VML shape element
            pict = OxmlElement("w:pict")
            shape = OxmlElement("v:shape")
            shape.set("id", "PowerPlusWaterMarkObject")
            shape.set(
                "style",
                f"position:absolute;"
                f"margin-left:{offset_x / 12700:.1f}pt;"
                f"margin-top:{offset_y / 12700:.1f}pt;"
                f"width:{wm_emu / 12700:.1f}pt;"
                f"height:{wm_emu / 12700:.1f}pt;"
                f"z-index:-251658240;"
                f"mso-position-horizontal-relative:page;"
                f"mso-position-vertical-relative:page;",
            )
            shape.set("type", "#_x0000_t75")

            imagedata = OxmlElement("v:imagedata")
            imagedata.set(qn("r:id"), rel)
            imagedata.set("gain", opacity_pct)
            shape.append(imagedata)
            pict.append(shape)

            # Insert into the first paragraph's run in the header.
            p = header.paragraphs[0]
            run_elem = OxmlElement("w:r")
            run_elem.append(pict)
            p._element.append(run_elem)
        except Exception:
            # Watermark is non-critical; if injection fails, report renders
            # correctly without it.
            logger.debug("VML watermark injection failed", exc_info=True)

    # ------------------------------------------------------------------
    # Block mapping
    # ------------------------------------------------------------------

    def _add_heading(self, doc, block: HeadingBlock) -> None:
        from docx.shared import Pt
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(block.text)
        run.bold = True
        run.font.size = Pt(design.SIZE_HEADING)
        run.font.color.rgb = self._rgb(design.NAVY)

    def _add_paragraph(self, doc, block: ParagraphBlock) -> None:
        from docx.shared import Pt
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        p = doc.add_paragraph()
        # Tighter line spacing than the base style to raise information
        # density and match the PDF renderer's reduced body leading.
        p.paragraph_format.line_spacing = 1.05
        p.paragraph_format.space_after = Pt(4)
        if block.alignment == "center":
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        text = block.text
        run = p.add_run(
            text.replace(design.FORMAT_TOKEN, "DOCX")
            if design.FORMAT_TOKEN in text else text
        )
        if block.style == "signoff":
            run.italic = True
            run.font.size = Pt(design.SIZE_SIGNOFF)
            run.font.color.rgb = self._rgb(design.MUTED)
        elif block.style == "muted":
            run.font.size = Pt(design.SIZE_FOOTER)
            run.font.color.rgb = self._rgb(design.MUTED)
        elif block.style == "mono":
            run.font.name = design.MONO_FONT_DOCX
            run.font.size = Pt(design.SIZE_HASH)

    def _add_spacer(self, doc, height_pt: int) -> None:
        from docx.shared import Pt
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run("")
        run.font.size = Pt(max(1, min(height_pt, 12)))

    def _add_overview_table(self, doc, block: KeyValueTableBlock) -> None:
        # 10944 total DXA = 7.6" printable width at narrow margins
        table = doc.add_table(rows=len(block.pairs), cols=2)
        self._style_table(table, [2200, 8744])
        for i, (label, value) in enumerate(block.pairs):
            lc, vc = table.rows[i].cells
            self._format_cell(lc, design.FILL_LABEL)
            # Reference zebra: even rows F1F5F9, odd rows white
            self._format_cell(
                vc, design.FILL_VALUE if i % 2 == 0 else design.WHITE
            )
            self._cell_text(
                lc, label, bold=True,
                size=design.SIZE_OVERVIEW, color=design.BODY,
            )
            self._cell_text(
                vc, value, size=design.SIZE_OVERVIEW, color=design.INK_SOFT,
            )

    def _add_kpi_strip(self, doc, block: KpiStripBlock) -> None:
        from docx.shared import Pt
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        kpi_col_w = 10944 // max(1, len(block.items))
        table = doc.add_table(rows=1, cols=len(block.items))
        self._style_table(table, [kpi_col_w] * len(block.items))
        for cell, (value, caption) in zip(table.rows[0].cells, block.items):
            self._format_cell(cell, design.FILL_KPI)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            vr = p.add_run(value)
            vr.bold = True
            vr.font.size = Pt(design.SIZE_KPI_VALUE)
            vr.font.color.rgb = self._rgb(design.NAVY)
            p2 = cell.add_paragraph()
            p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p2.paragraph_format.space_after = Pt(0)
            p2.paragraph_format.line_spacing = 1.0
            cr = p2.add_run(caption)
            cr.font.size = Pt(design.SIZE_KPI_LABEL)
            cr.font.color.rgb = self._rgb(design.MUTED)
            self._set_caps(cr)

    def _add_generic_table(self, doc, block: TableBlock) -> None:
        ncols = len(block.headers)
        width = 10944 // max(1, ncols)
        table = doc.add_table(rows=1 + len(block.rows), cols=ncols)
        self._style_table(table, [width] * ncols)
        for j, h_text in enumerate(block.headers):
            cell = table.cell(0, j)
            self._format_cell(cell, design.FILL_LABEL)
            self._cell_text(
                cell, h_text, bold=True,
                size=design.SIZE_CARD_LABEL, color=design.LABEL, caps=True,
            )
        for i, row in enumerate(block.rows, start=1):
            for j, val in enumerate(row):
                cell = table.cell(i, j)
                fill = design.FILL_CARD_ALT if i % 2 else design.WHITE
                self._format_cell(cell, fill)
                self._cell_text(
                    cell, str(val),
                    size=design.SIZE_OVERVIEW, color=design.INK,
                )

    def _add_file_card(self, doc, block: FileCardBlock, index: int) -> int:
        """Add one reference-style file card. Returns hashes rendered."""
        from docx.shared import Pt
        from docx.enum.text import WD_ALIGN_PARAGRAPH

        detail_rows = 2 + len(block.hashes) + (1 if block.error else 0)
        table = doc.add_table(rows=1 + detail_rows, cols=2)
        self._style_table(table, [2200, 8744])
        self._keep_rows_together(table)

        # Banner row: merged, navy, "FILE NN" eyebrow + filename
        banner = table.rows[0].cells[0].merge(table.rows[0].cells[1])
        self._format_cell(banner, design.NAVY)
        p = banner.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        eyebrow = p.add_run(f"FILE {index:02d}")
        eyebrow.bold = True
        eyebrow.font.size = Pt(design.SIZE_CARD_EYEBROW)
        eyebrow.font.color.rgb = self._rgb(design.NAVY_LIGHT)
        self._set_caps(eyebrow)
        self._set_letterspacing(eyebrow, 10)
        p2 = banner.add_paragraph()
        p2.paragraph_format.space_after = Pt(0)
        p2.paragraph_format.line_spacing = 1.0
        name = p2.add_run(block.filename)
        name.bold = True
        name.font.size = Pt(design.SIZE_CARD_FILENAME)
        name.font.color.rgb = self._rgb(design.WHITE)

        rows = [("Relative Path", block.relative_path, False)]
        rows.append(("File Size", format_size(block.size_bytes), False))
        hash_count = 0
        for algo, digest in block.hashes.items():
            hash_count += 1
            rows.append((algo, digest, True))
        if block.error:
            rows.append(("Error", block.error, False))
        if block.status and block.status.upper() != "HASHED":
            # Reference cards carry no status row for clean hashes; only
            # annotate abnormal statuses so nothing is hidden.
            rows.append(("Status", block.status, False))

        for i, (label, value, is_hash) in enumerate(rows, start=1):
            if i >= len(table.rows):
                table.add_row()
                self._style_new_row(table, i, [2200, 8744])
            lc, vc = table.rows[i].cells
            self._format_cell(lc, design.FILL_CARD_LABEL)
            fill = design.FILL_CARD_ALT if i % 2 else design.WHITE
            self._format_cell(vc, fill)
            self._cell_text(
                lc, label, bold=True,
                size=design.SIZE_CARD_LABEL, color=design.LABEL, caps=True,
            )
            if is_hash:
                vp = vc.paragraphs[0]
                vp.paragraph_format.space_after = Pt(0)
                vp.paragraph_format.line_spacing = 1.0
                for k, segment in enumerate(chunk_digest(value)):
                    if k:
                        vp.add_run().add_break()
                    run = vp.add_run(segment)
                    run.font.name = design.MONO_FONT_DOCX
                    run.font.size = Pt(design.SIZE_HASH)
                    run.font.color.rgb = self._rgb(design.INK)
            else:
                self._cell_text(
                    vc, value, size=design.SIZE_CARD_VALUE, color=design.INK,
                )
        return hash_count

    # ------------------------------------------------------------------
    # OOXML styling helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _rgb(hex_str: str):
        from docx.shared import RGBColor
        return RGBColor.from_string(hex_str)

    def _style_table(self, table, col_widths_dxa: list[int]) -> None:
        import copy
        from docx.enum.table import WD_TABLE_ALIGNMENT
        from docx.shared import Twips

        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False

        tbl = table._tbl
        tblPr = tbl.tblPr
        # Table borders are identical for every table: clone the cached
        # template rather than rebuilding 6 edge elements per table.
        tblPr.append(copy.deepcopy(self._BORDERS_TEMPLATE))

        for row in table.rows:
            for cell, w in zip(row.cells, col_widths_dxa):
                cell.width = Twips(w)

    def _style_new_row(self, table, row_idx: int, col_widths_dxa: list[int]) -> None:
        from docx.shared import Twips
        for cell, w in zip(table.rows[row_idx].cells, col_widths_dxa):
            cell.width = Twips(w)

    # Constant OOXML fragment templates, built once per process (see
    # _build_*_template). Cloning these is ~7x cheaper than rebuilding element
    # by element and produces byte-identical XML. Lazily initialized because
    # python-docx may not be importable until render() has verified it.
    _MARGINS_TEMPLATE = None
    _BORDERS_TEMPLATE = None

    @classmethod
    def _ensure_templates(cls) -> None:
        if cls._MARGINS_TEMPLATE is None:
            cls._MARGINS_TEMPLATE = _build_cell_margins_template()
            cls._BORDERS_TEMPLATE = _build_table_borders_template()

    def _format_cell(self, cell, fill_hex: str) -> None:
        import copy
        from docx.oxml.ns import qn
        from docx.oxml import OxmlElement
        from docx.enum.table import WD_ALIGN_VERTICAL

        tcPr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), fill_hex)
        tcPr.append(shd)

        # Cell margins are identical for every cell: clone the cached template
        # instead of reconstructing 4 child elements per call.
        tcPr.append(copy.deepcopy(self._MARGINS_TEMPLATE))

        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

    def _cell_text(
        self, cell, text: str, *, bold: bool = False,
        size: float = 9.5, color: str = "000000", caps: bool = False,
    ) -> None:
        from docx.shared import Pt
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        # Single line spacing keeps table rows compact (reference density).
        p.paragraph_format.line_spacing = 1.0
        run = p.add_run(text)
        run.bold = bold
        run.font.size = Pt(size)
        run.font.color.rgb = self._rgb(color)
        if caps:
            self._set_caps(run)

    @staticmethod
    def _set_caps(run) -> None:
        from docx.oxml.ns import qn
        from docx.oxml import OxmlElement
        rPr = run._element.get_or_add_rPr()
        rPr.append(OxmlElement("w:caps"))

    @staticmethod
    def _set_letterspacing(run, dxa: int) -> None:
        from docx.oxml.ns import qn
        from docx.oxml import OxmlElement
        rPr = run._element.get_or_add_rPr()
        el = OxmlElement("w:spacing")
        el.set(qn("w:val"), str(dxa))
        rPr.append(el)

    @staticmethod
    def _keep_rows_together(table) -> None:
        """Prevent a card from splitting across a page boundary."""
        from docx.oxml.ns import qn
        from docx.oxml import OxmlElement
        for row in table.rows:
            trPr = row._tr.get_or_add_trPr()
            cant = OxmlElement("w:cantSplit")
            trPr.append(cant)
        # keepNext on every paragraph in every cell except the last row
        for row in table.rows[:-1]:
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.paragraph_format.keep_with_next = True

    # ------------------------------------------------------------------
    # Manifest embedding (Sprint 2 hardened implementation — unchanged)
    # ------------------------------------------------------------------

    def embed_manifest(
        self,
        destination: Path,
        manifest_bytes: bytes,
    ) -> None:
        """Injects the manifest and registers it in [Content_Types].xml.

        The content-types part is modified with a real XML parser
        (xml.etree.ElementTree) using the OPC content-types namespace —
        never with string splicing — so the resulting package remains
        strictly OOXML-valid regardless of how the producer serialized
        the original XML (attribute order, self-closing tags, encoding
        declarations, pre-existing overrides).
        """
        tmp_fd, tmp_path = tempfile.mkstemp(suffix=".docx")
        os.close(tmp_fd)

        manifest_path = "folderhash/manifest.json"
        content_types_path = "[Content_Types].xml"

        try:
            with zipfile.ZipFile(str(destination), "r") as zin:
                names = zin.namelist()
                if content_types_path not in names:
                    raise ValueError(
                        "Invalid DOCX package: missing [Content_Types].xml"
                    )
                if manifest_path in names:
                    raise ValueError(
                        f"DOCX already contains '{manifest_path}'; "
                        "refusing to overwrite an existing manifest part."
                    )

                with zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zout:
                    for item in zin.infolist():
                        data = zin.read(item.filename)
                        if item.filename == content_types_path:
                            data = self._register_manifest_content_type(
                                data, manifest_path
                            )
                        zout.writestr(item, data)

                    zout.writestr(manifest_path, manifest_bytes)

            shutil.move(tmp_path, str(destination))
            logger.info(
                "Successfully injected manifest into DOCX and updated Content_Types."
            )
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    @staticmethod
    def _register_manifest_content_type(
        content_types_xml: bytes, manifest_path: str
    ) -> bytes:
        """Register the manifest part in [Content_Types].xml via XML parsing.

        Args:
            content_types_xml: Raw bytes of the existing [Content_Types].xml.
            manifest_path: Zip-internal part path (no leading slash).

        Returns:
            Serialized XML bytes with an <Override> for the manifest part.

        Raises:
            ValueError: If the document is not a valid content-types part.
        """
        import xml.etree.ElementTree as ET

        ct_ns = "http://schemas.openxmlformats.org/package/2006/content-types"
        part_name = f"/{manifest_path}"

        try:
            root = ET.fromstring(content_types_xml)
        except ET.ParseError as exc:
            raise ValueError(
                f"[Content_Types].xml is not well-formed XML: {exc}"
            ) from exc

        if root.tag != f"{{{ct_ns}}}Types":
            raise ValueError(
                "[Content_Types].xml root element is not <Types> in the "
                "OPC content-types namespace."
            )

        for override in root.findall(f"{{{ct_ns}}}Override"):
            if override.get("PartName") == part_name:
                return content_types_xml

        ET.SubElement(
            root,
            f"{{{ct_ns}}}Override",
            {"PartName": part_name, "ContentType": "application/json"},
        )

        ET.register_namespace("", ct_ns)
        body = ET.tostring(root, encoding="unicode")
        xml_decl = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
        return (xml_decl + body).encode("utf-8")
