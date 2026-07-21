"""Per-stage tracemalloc memory profiler for Export Engine v2.

Runs the real pipeline stage-by-stage and reports peak traced memory for
each stage in isolation, so allocation hotspots and objects held longer
than needed are visible. Not part of the production path.

Usage:
    python -m benchmarks.mem_profile [n_files]
"""
from __future__ import annotations

import gc
import sys
import tracemalloc
from pathlib import Path

# Ensure the desktop package root is importable when run as a script.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks._synth import make_report_data  # noqa: E402
from app.services.export import design  # noqa: E402
from app.services.export.theme import LIGHT_THEME  # noqa: E402
from app.services.export.validator import ReportValidator  # noqa: E402
from app.services.export.layout.engine import LayoutEngine  # noqa: E402
from app.services.export.layout.pagination import (  # noqa: E402
    PaginationEngine,
    RenderingContext,
    PageDimensions,
    MarginDefinitions,
)
from app.services.export.renderers.pdf_renderer import PdfRenderer  # noqa: E402
from app.services.export.renderers.docx_renderer import DocxRenderer  # noqa: E402


def _mb(nbytes: int) -> float:
    return round(nbytes / (1024 * 1024), 2)


def _context() -> RenderingContext:
    logo = Path(__file__).resolve().parents[1] / "assets" / "branding" / "report_logo.png"
    return RenderingContext(
        theme=LIGHT_THEME,
        locale="en-US",
        page_size=PageDimensions(width_pt=612.0, height_pt=792.0),
        margins=MarginDefinitions(
            top_pt=72 + design.HEADER_BAND, bottom_pt=72, left_pt=90, right_pt=90,
        ),
        branding_logo_path=str(logo) if logo.exists() else None,
    )


def _measure(label: str, fn):
    """Run *fn* under a fresh tracemalloc window; return (result, peak_mb)."""
    gc.collect()
    tracemalloc.start()
    try:
        result = fn()
    finally:
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
    print(f"  {label:<34} peak +{_mb(peak):>8} MB")
    return result, _mb(peak)


def profile(n: int, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"\n=== Memory profile: {n:,} files ===")

    data, _ = _measure("build ReportData (synth)", lambda: make_report_data(n))
    ctx = _context()

    _measure("ReportValidator.validate", lambda: ReportValidator.validate(data))

    layout = LayoutEngine()
    blocks, _ = _measure("LayoutEngine.build", lambda: layout.build(data))

    pager = PaginationEngine()
    pages, _ = _measure("PaginationEngine.paginate", lambda: pager.paginate(blocks, ctx))
    print(f"  -> {len(blocks):,} blocks, {len(pages):,} pages")

    pdf_path = out_dir / f"mem_{n}.pdf"
    _measure("PdfRenderer.render", lambda: PdfRenderer().render(pages, pdf_path, ctx))

    docx_path = out_dir / f"mem_{n}.docx"
    _measure("DocxRenderer.render", lambda: DocxRenderer().render(pages, docx_path, ctx))


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10_000
    profile(n, Path(__file__).resolve().parent / "output")
