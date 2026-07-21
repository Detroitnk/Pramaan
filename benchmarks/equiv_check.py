"""Output-equivalence checker for the DOCX renderer optimization (P3).

Proving an optimization is behavior-preserving requires comparing the OLD and
NEW code paths on *identical* input, in one process. A cross-process hash does
NOT work here: ``ReportData.generated_at_iso`` is a wall-clock timestamp that is
embedded into ``word/document.xml`` itself, so two separate renders of "the same"
report legitimately differ. (That is data-driven non-determinism, not a renderer
bug — same-process renders of one ReportData are byte-identical.)

This harness renders one fixed dataset twice in a single process:
  * NEW: the current template-clone ``_format_cell`` / ``_style_table``.
  * OLD: the pre-optimization element-by-element reconstruction (defined below).
and asserts ``word/document.xml`` is byte-identical between them.

Usage:
    python -m benchmarks.equiv_check [n_files]     # default 400
"""
from __future__ import annotations

import sys
import types
import zipfile
from pathlib import Path

from benchmarks._synth import make_report_data
from app.services.export import design
from app.services.export.theme import LIGHT_THEME
from app.services.export.validator import ReportValidator
from app.services.export.layout.engine import LayoutEngine
from app.services.export.layout.pagination import (
    PaginationEngine, RenderingContext, PageDimensions, MarginDefinitions,
)
from app.services.export.renderers.registry import RendererRegistry
from app.services.export.renderers import docx_renderer as M
from app.services.export.renderers.docx_renderer import DocxRenderer

RendererRegistry.register("docx", DocxRenderer)

OUTPUT_DIR = Path(__file__).resolve().parent / "output"


def _build_pages(data):
    ReportValidator().validate(data)
    blocks = LayoutEngine().build(data)
    logo = Path(__file__).resolve().parents[1] / "assets" / "branding" / "report_logo.png"
    context = RenderingContext(
        theme=LIGHT_THEME, locale="en-US",
        page_size=PageDimensions(width_pt=612.0, height_pt=792.0),
        margins=MarginDefinitions(
            top_pt=72 + design.HEADER_BAND, bottom_pt=72, left_pt=90, right_pt=90,
        ),
        branding_logo_path=str(logo) if logo.exists() else None,
    )
    return PaginationEngine().paginate(blocks, context), context


# --- Pre-optimization reconstruction path (the OLD behavior) ----------------
def _old_format_cell(self, cell, fill_hex):
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    from docx.enum.table import WD_ALIGN_VERTICAL
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex)
    tcPr.append(shd)
    mar = OxmlElement("w:tcMar")
    for side, w in M._CELL_MARGINS_DXA.items():
        el = OxmlElement(f"w:{side}")
        el.set(qn("w:w"), str(w))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tcPr.append(mar)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def _old_style_table(self, table, col_widths_dxa):
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.shared import Twips
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), M._BORDER["val"])
        el.set(qn("w:sz"), str(M._BORDER["sz"]))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), M._BORDER["color"])
        borders.append(el)
    tblPr.append(borders)
    for row in table.rows:
        for cell, w in zip(row.cells, col_widths_dxa):
            cell.width = Twips(w)


def _document_xml(dest: Path) -> bytes:
    with zipfile.ZipFile(dest) as z:
        return z.read("word/document.xml")


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    data = make_report_data(n)          # ONE dataset -> identical content
    pages, context = _build_pages(data)

    new_r = DocxRenderer()
    new_dest = OUTPUT_DIR / f"equiv_new_{n}.docx"
    if new_dest.exists():
        new_dest.unlink()
    new_r.render(pages, new_dest, context)
    new_xml = _document_xml(new_dest)

    old_r = DocxRenderer()
    old_r._format_cell = types.MethodType(_old_format_cell, old_r)
    old_r._style_table = types.MethodType(_old_style_table, old_r)
    old_dest = OUTPUT_DIR / f"equiv_old_{n}.docx"
    if old_dest.exists():
        old_dest.unlink()
    old_r.render(pages, old_dest, context)
    old_xml = _document_xml(old_dest)

    identical = new_xml == old_xml
    print(f"EQUIV DOCX n={n} pages={len(pages)} "
          f"new={len(new_xml)}B old={len(old_xml)}B "
          f"document.xml byte-identical={identical}")
    if not identical:
        for i, (a, b) in enumerate(zip(new_xml, old_xml)):
            if a != b:
                print(f"  first diff at byte {i}")
                print(f"  NEW: {new_xml[max(0,i-60):i+30]!r}")
                print(f"  OLD: {old_xml[max(0,i-60):i+30]!r}")
                break
        sys.exit(1)


if __name__ == "__main__":
    main()
