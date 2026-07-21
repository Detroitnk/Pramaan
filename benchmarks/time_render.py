"""Clean before/after timing harness for the Export Engine v2 renderers (P3).

Runs the render stage (optionally + embed) REPEATS times on pre-built pages and
reports min/median/mean wall time in ms. No profiler and no tracemalloc, so the
numbers reflect the production path. Data gen + layout + pagination happen once,
outside the timed loop.

Usage:
    python -m benchmarks.time_render <format> <n_files> [--repeats R] [--embed]
"""
from __future__ import annotations

import argparse
import json
import statistics
import time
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
from app.services.export.renderers.pdf_renderer import PdfRenderer
from app.services.export.renderers.docx_renderer import DocxRenderer

RendererRegistry.register("pdf", PdfRenderer)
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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("format", choices=["pdf", "docx"])
    ap.add_argument("n", type=int)
    ap.add_argument("--repeats", type=int, default=5)
    ap.add_argument("--embed", action="store_true")
    args = ap.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    data = make_report_data(args.n)
    pages, context = _build_pages(data)
    renderer = RendererRegistry.get_renderer(args.format)
    manifest_bytes = json.dumps(data.manifest_dict, separators=(",", ":")).encode("utf-8")

    samples = []
    dest = OUTPUT_DIR / f"time_{args.n}.{args.format}"
    for _ in range(args.repeats):
        if dest.exists():
            dest.unlink()
        t0 = time.monotonic()
        renderer.render(pages, dest, context)
        if args.embed:
            renderer.embed_manifest(dest, manifest_bytes)
        samples.append((time.monotonic() - t0) * 1000)

    size = dest.stat().st_size
    print(f"TIME {args.format.upper()} n={args.n} pages={len(pages)} "
          f"repeats={args.repeats} embed={args.embed} "
          f"min={min(samples):.0f}ms median={statistics.median(samples):.0f}ms "
          f"mean={statistics.mean(samples):.0f}ms out={size/1048576:.2f}MB")


if __name__ == "__main__":
    main()
