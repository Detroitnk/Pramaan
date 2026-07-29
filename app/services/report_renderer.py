"""Report renderers for PDF and DOCX export formats.

Each renderer takes a canonical manifest dict (produced by
``ManifestGenerator.generate_dict()``) and session metadata, and produces
a professional binary report file with the manifest embedded as an
extractable attachment.

Architecture:
    ScanSession
        → ManifestGenerator.generate_dict()   (existing, unchanged)
        → Canonical Manifest Dict
        → PdfReportRenderer / DocxReportRenderer
        → Binary report file with embedded manifest

The manifest is the single source of truth.  Renderers never generate
manifest data themselves; they only format and embed it.
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

try:
    from app.diagnostics.instrumentation import instrument_diagnostic, set_state
except ImportError:
    def instrument_diagnostic(*args, **kwargs):
        def decorator(func):
            return func
        return decorator
    def set_state(state):
        pass


def _display_ts(iso_str: str) -> str:
    """Format an ISO timestamp per the app Display Policy for report bodies.

    Falls back to the raw string on parse failure and 'N/A' when empty.
    """
    if not iso_str:
        return "N/A"
    try:
        from app.utils import time_utils
        return time_utils.format_display_datetime(iso_str)
    except ValueError:
        return iso_str


@dataclass(frozen=True)
class ReportMetadata:
    """Metadata passed to report renderers alongside the manifest.

    Populated from the ExportRequest / ScanSession by the ExportService
    before calling the renderer.
    """

    title: str = "Pramaan Integrity Report"
    folder: str = ""
    author: str = ""
    algorithms: list[str] | None = None
    started_at: str = ""
    completed_at: str = ""
    session_id: str = ""
    files_hashed: int = 0
    files_skipped: int = 0
    errors: int = 0
    elapsed_seconds: float = 0.0
    duplicate_groups: int = 0
    duplicate_files: int = 0
    wasted_space: int = 0
    # Phase 1F: forensic acquisition metrics (optional; default to a complete
    # acquisition so reports generated without this data read sensibly).
    files_discovered: int = 0
    files_acquired: int = 0
    files_unacquired: int = 0
    evidence_completeness: float = 100.0


class PdfReportRenderer:
    """Renders a professional PDF report with an embedded JSON manifest.

    The manifest is attached to the PDF as a file attachment annotation,
    making it extractable by ``ManifestExtractor.extract_from_pdf()``.
    """

    @instrument_diagnostic("EXPORT", "render_pdf", measure_cpu=True)
    def render(
        self,
        manifest_dict: dict[str, Any],
        metadata: ReportMetadata,
        output_path: Path,
    ) -> None:
        """Generate a PDF report at *output_path*.

        Args:
            manifest_dict: Canonical manifest from ManifestGenerator.generate_dict().
            metadata: Report metadata for the cover page.
            output_path: Destination file path.
        """
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import cm
        from reportlab.lib.colors import HexColor
        from reportlab.platypus import (
            SimpleDocTemplate,
            Paragraph,
            Spacer,
            Table,
            TableStyle,
        )
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER, TA_LEFT

        output_path.parent.mkdir(parents=True, exist_ok=True)

        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=A4,
            leftMargin=2 * cm,
            rightMargin=2 * cm,
            topMargin=2 * cm,
            bottomMargin=2 * cm,
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Heading1"],
            fontSize=20,
            spaceAfter=12,
            textColor=HexColor("#1f2937"),
            alignment=TA_CENTER,
        )
        heading_style = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            fontSize=13,
            spaceBefore=18,
            spaceAfter=8,
            textColor=HexColor("#4f6bed"),
        )
        body_style = ParagraphStyle(
            "BodyText",
            parent=styles["Normal"],
            fontSize=9,
            leading=13,
            textColor=HexColor("#374151"),
        )
        mono_style = ParagraphStyle(
            "MonoText",
            parent=styles["Normal"],
            fontName="Courier",
            fontSize=7,
            leading=9,
            textColor=HexColor("#6b7280"),
        )

        story: list[Any] = []

        # -- Title -----------------------------------------------------------
        story.append(Paragraph(metadata.title, title_style))
        story.append(Spacer(1, 6))
        story.append(Paragraph(
            f"Generated: {_display_ts(datetime.now(timezone.utc).isoformat())}",
            ParagraphStyle("Timestamp", parent=body_style, alignment=TA_CENTER,
                           textColor=HexColor("#9ca3af"), fontSize=8),
        ))
        story.append(Spacer(1, 20))

        # -- Scan Information ------------------------------------------------
        story.append(Paragraph("Scan Information", heading_style))
        info_data = [
            ["Folder", metadata.folder or "N/A"],
            ["Session ID", metadata.session_id or "N/A"],
            ["Algorithms", ", ".join(metadata.algorithms or []) or "N/A"],
            ["Started", _display_ts(metadata.started_at)],
            ["Completed", _display_ts(metadata.completed_at)],
            ["Files Hashed", str(metadata.files_hashed)],
            ["Files Skipped", str(metadata.files_skipped)],
            ["Errors", str(metadata.errors)],
            ["Elapsed", f"{metadata.elapsed_seconds:.2f}s"],
        ]
        if metadata.duplicate_groups > 0:
            info_data.append(["Duplicate Groups", str(metadata.duplicate_groups)])
            info_data.append(["Duplicate Files", str(metadata.duplicate_files)])

        info_table = Table(info_data, colWidths=[4 * cm, 12 * cm])
        info_table.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("TEXTCOLOR", (0, 0), (0, -1), HexColor("#6b7280")),
            ("TEXTCOLOR", (1, 0), (1, -1), HexColor("#1f2937")),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("LINEBELOW", (0, 0), (-1, -2), 0.5, HexColor("#e5e7eb")),
        ]))
        story.append(info_table)
        story.append(Spacer(1, 16))

        # -- File Results (first N files) ------------------------------------
        files = manifest_dict.get("files", [])
        algorithms = manifest_dict.get("algorithms", [])

        story.append(Paragraph(
            f"File Hashes ({len(files)} files)", heading_style
        ))

        if files:
            # Show up to 500 files in the PDF to keep file size reasonable
            display_files = files[:500]
            header = ["File", "Size"]
            for algo in algorithms[:3]:  # Max 3 algorithm columns
                header.append(algo)

            table_data = [header]
            for f in display_files:
                row = [
                    Paragraph(str(f.get("path", "")), mono_style),
                    str(f.get("size", "")),
                ]
                hashes = f.get("hashes", {})
                for algo in algorithms[:3]:
                    digest = hashes.get(algo, "")
                    row.append(Paragraph(digest[:16] + "..." if len(digest) > 16 else digest, mono_style))
                table_data.append(row)

            col_widths = [7 * cm, 2.5 * cm] + [2.5 * cm] * min(len(algorithms), 3)
            file_table = Table(table_data, colWidths=col_widths, repeatRows=1)
            file_table.setStyle(TableStyle([
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("FONTSIZE", (0, 1), (-1, -1), 7),
                ("BACKGROUND", (0, 0), (-1, 0), HexColor("#f3f4f6")),
                ("TEXTCOLOR", (0, 0), (-1, 0), HexColor("#6b7280")),
                ("LINEBELOW", (0, 0), (-1, 0), 1, HexColor("#d1d5db")),
                ("LINEBELOW", (0, 1), (-1, -1), 0.3, HexColor("#e5e7eb")),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]))
            story.append(file_table)

            if len(files) > 500:
                story.append(Spacer(1, 8))
                story.append(Paragraph(
                    f"... and {len(files) - 500} more files (see embedded manifest for complete data)",
                    ParagraphStyle("Truncation", parent=body_style,
                                   textColor=HexColor("#9ca3af"), fontSize=8),
                ))

        story.append(Spacer(1, 20))

        # -- Footer ----------------------------------------------------------
        story.append(Paragraph(
            "This report contains an embedded cryptographic manifest. "
            "Use Pramaan to verify data integrity directly from this PDF.",
            ParagraphStyle("Footer", parent=body_style, alignment=TA_CENTER,
                           textColor=HexColor("#9ca3af"), fontSize=7),
        ))

        doc.build(story)

        # -- Embed the manifest as a PDF file attachment ---------------------
        self._embed_manifest(output_path, manifest_dict)

        logger.info("PDF report generated: %s", output_path)

    def _embed_manifest(
        self, pdf_path: Path, manifest_dict: dict[str, Any]
    ) -> None:
        """Attach the manifest JSON as an embedded file in the PDF."""
        import pikepdf

        manifest_bytes = json.dumps(manifest_dict, indent=2, ensure_ascii=False).encode("utf-8")

        import io
        pdf_content = pdf_path.read_bytes()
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
            )

            if "/Names" not in pdf.Root:
                pdf.Root["/Names"] = pikepdf.Dictionary()
            if "/EmbeddedFiles" not in pdf.Root["/Names"]:
                pdf.Root["/Names"]["/EmbeddedFiles"] = pikepdf.Dictionary()

            pdf.Root["/Names"]["/EmbeddedFiles"]["/Names"] = pikepdf.Array([
                pikepdf.String("manifest.json"),
                filespec,
            ])

            with pdf_path.open("wb") as out:
                pdf.save(out)


class DocxReportRenderer:
    """Renders a professional DOCX report with an embedded JSON manifest.

    The manifest is stored as a custom XML part inside the DOCX (which is
    a ZIP archive), making it extractable by
    ``ManifestExtractor.extract_from_docx()``.
    """

    #: The relationship type used to identify the embedded manifest part.
    MANIFEST_RELATIONSHIP_TYPE = (
        "http://schemas.folderhash.dev/manifest"
    )
    #: The part name inside the DOCX ZIP where the manifest is stored.
    MANIFEST_PART_NAME = "/folderhash/manifest.json"

    @instrument_diagnostic("EXPORT", "render_docx", measure_cpu=True)
    def render(
        self,
        manifest_dict: dict[str, Any],
        metadata: ReportMetadata,
        output_path: Path,
    ) -> None:
        """Generate a DOCX report at *output_path*.

        Args:
            manifest_dict: Canonical manifest from ManifestGenerator.generate_dict().
            metadata: Report metadata for the cover page.
            output_path: Destination file path.
        """
        from docx import Document
        from docx.shared import Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH

        output_path.parent.mkdir(parents=True, exist_ok=True)

        doc = Document()

        # -- Style configuration ---------------------------------------------
        style = doc.styles["Normal"]
        font = style.font
        font.name = "Segoe UI"
        font.size = Pt(9)
        font.color.rgb = RGBColor(0x37, 0x41, 0x51)

        # -- Title -----------------------------------------------------------
        title = doc.add_heading(metadata.title, level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in title.runs:
            run.font.color.rgb = RGBColor(0x1F, 0x29, 0x37)

        ts = doc.add_paragraph()
        ts.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = ts.add_run(
            f"Generated: {_display_ts(datetime.now(timezone.utc).isoformat())}"
        )
        run.font.size = Pt(8)
        run.font.color.rgb = RGBColor(0x9C, 0xA3, 0xAF)

        # -- Scan Information ------------------------------------------------
        doc.add_heading("Scan Information", level=1)
        info_pairs = [
            ("Folder", metadata.folder or "N/A"),
            ("Session ID", metadata.session_id or "N/A"),
            ("Algorithms", ", ".join(metadata.algorithms or []) or "N/A"),
            ("Started", _display_ts(metadata.started_at)),
            ("Completed", _display_ts(metadata.completed_at)),
            ("Files Hashed", str(metadata.files_hashed)),
            ("Files Skipped", str(metadata.files_skipped)),
            ("Errors", str(metadata.errors)),
            ("Elapsed", f"{metadata.elapsed_seconds:.2f}s"),
        ]
        if metadata.duplicate_groups > 0:
            info_pairs.append(("Duplicate Groups", str(metadata.duplicate_groups)))
            info_pairs.append(("Duplicate Files", str(metadata.duplicate_files)))

        info_table = doc.add_table(rows=len(info_pairs), cols=2)
        info_table.style = "Light Grid Accent 1"
        for i, (label, value) in enumerate(info_pairs):
            info_table.cell(i, 0).text = label
            info_table.cell(i, 1).text = value
            for cell in info_table.row_cells(i):
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.size = Pt(9)

        doc.add_paragraph()  # Spacer

        # -- File Results Table ----------------------------------------------
        files = manifest_dict.get("files", [])
        algorithms = manifest_dict.get("algorithms", [])
        display_files = files[:500]

        doc.add_heading(f"File Hashes ({len(files)} files)", level=1)

        if display_files:
            headers = ["File", "Size"] + algorithms[:3]
            file_table = doc.add_table(
                rows=1 + len(display_files), cols=len(headers)
            )
            file_table.style = "Light Grid Accent 1"

            # Header row
            for j, h in enumerate(headers):
                cell = file_table.cell(0, j)
                cell.text = h
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.bold = True
                        run.font.size = Pt(8)

            # Data rows
            for i, f in enumerate(display_files, start=1):
                file_table.cell(i, 0).text = str(f.get("path", ""))
                file_table.cell(i, 1).text = str(f.get("size", ""))
                hashes = f.get("hashes", {})
                for j, algo in enumerate(algorithms[:3]):
                    digest = hashes.get(algo, "")
                    file_table.cell(i, 2 + j).text = (
                        digest[:20] + "..." if len(digest) > 20 else digest
                    )

            if len(files) > 500:
                p = doc.add_paragraph()
                run = p.add_run(
                    f"... and {len(files) - 500} more files "
                    "(see embedded manifest for complete data)"
                )
                run.font.size = Pt(8)
                run.font.color.rgb = RGBColor(0x9C, 0xA3, 0xAF)

        # -- Footer ----------------------------------------------------------
        doc.add_paragraph()
        footer = doc.add_paragraph()
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = footer.add_run(
            "This report contains an embedded cryptographic manifest. "
            "Use Pramaan to verify data integrity directly "
            "from this DOCX."
        )
        run.font.size = Pt(7)
        run.font.color.rgb = RGBColor(0x9C, 0xA3, 0xAF)

        doc.save(str(output_path))

        # -- Embed manifest into the DOCX ZIP --------------------------------
        self._embed_manifest(output_path, manifest_dict)

        logger.info("DOCX report generated: %s", output_path)

    def _embed_manifest(
        self, docx_path: Path, manifest_dict: dict[str, Any]
    ) -> None:
        """Store the manifest JSON inside the DOCX ZIP archive."""
        import zipfile
        import tempfile
        import shutil

        manifest_bytes = json.dumps(
            manifest_dict, indent=2, ensure_ascii=False
        ).encode("utf-8")

        # DOCX is a ZIP file.  We add the manifest as a custom part.
        tmp_fd, tmp_path = tempfile.mkstemp(suffix=".docx")
        os.close(tmp_fd)
        try:
            with zipfile.ZipFile(str(docx_path), "r") as zin:
                with zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zout:
                    for item in zin.infolist():
                        data = zin.read(item.filename)
                        zout.writestr(item, data)
                    # Add the manifest as a custom entry
                    zout.writestr(
                        "folderhash/manifest.json", manifest_bytes
                    )
            shutil.move(tmp_path, str(docx_path))
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
