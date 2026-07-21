"""cProfile harness for the Export Engine v2 renderers (Priority 3).

Profiles the render stage in isolation for one format at one size, printing
the top cumulative-time hotspots. Data generation, layout, and pagination run
BEFORE profiling starts, so the numbers reflect only ``renderer.render(...)``
plus (optionally) ``embed_manifest`` — the two stages Priority 3 may optimize.

Usage:
    python -m benchmarks.profile_render <format> <n_files> [--sort cumtime|tottime] [--top N] [--embed]

Example:
    python -m benchmarks.profile_render pdf 5000
    python -m benchmarks.profile_render docx 5000 --sort tottime --top 30
"""
from __future__ import annotations

import argparse
import cProfile
import io
import json
import pstats
import time
from pathlib import Path

from benchmarks._synth import make_report_data
from app.services.export import design
from app.services.export.theme import LIGHT_THEME
from app.services.export.validator import ReportValidator
from app.services.export.layout.engine import LayoutEngine
from app.services.export.layout.pagination import (
    PaginationEngine,
    RenderingContext,
    PageDimensions,
    MarginDefinitions,
)
from app.services.export.renderers.registry import RendererRegistry
from app.services.export.renderers.pdf_renderer import PdfRenderer
from app.services.export.renderers.docx_renderer import DocxRenderer

# Renderers are registered as an import side-effect of engine.py in production;
# register them directly here so the harness doesn't pull in the orchestrator.
RendererRegistry.register("pdf", PdfRenderer)
RendererRegistry.register("docx", DocxRenderer)

OUTPUT_DIR = Path(__file__).resolve().parent / "output"


def _build_pages(data):
    """Run validate -> layout -> paginate (everything before render)."""
    ReportValidator().validate(data)
    blocks = LayoutEngine().build(data)
    logo = Path(__file__).resolve().parents[1] / "assets" / "branding" / "report_logo.png"
    context = RenderingContext(
        theme=LIGHT_THEME,
        locale="en-US",
        page_size=PageDimensions(width_pt=612.0, height_pt=792.0),
        margins=MarginDefinitions(
            top_pt=72 + design.HEADER_BAND, bottom_pt=72,
            left_pt=90, right_pt=90,
        ),
        branding_logo_path=str(logo) if logo.exists() else None,
    )
    pages = PaginationEngine().paginate(blocks, context)
    return pages, context


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("format", choices=["pdf", "docx"])
    ap.add_argument("n", type=int)
    ap.add_argument("--sort", default="cumtime", choices=["cumtime", "tottime"])
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--embed", action="store_true",
                    help="also profile embed_manifest()")
    args = ap.parse_args()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    dest = OUTPUT_DIR / f"profile_{args.n}.{args.format}"

    print(f"Preparing {args.n:,} files ({args.format}) ...", flush=True)
    data = make_report_data(args.n)
    pages, context = _build_pages(data)
    renderer = RendererRegistry.get_renderer(args.format)
    manifest_bytes = json.dumps(data.manifest_dict, separators=(",", ":")).encode("utf-8")

    profiler = cProfile.Profile()
    t0 = time.monotonic()
    profiler.enable()
    result, diag = renderer.render(pages, dest, context)
    if args.embed:
        renderer.embed_manifest(dest, manifest_bytes)
    profiler.disable()
    wall_ms = int((time.monotonic() - t0) * 1000)

    stats_buf = io.StringIO()
    ps = pstats.Stats(profiler, stream=stats_buf).sort_stats(args.sort)
    ps.print_stats(args.top)

    print(f"\n{'='*72}")
    print(f"PROFILE  {args.format.upper()}  n={args.n:,}  pages={len(pages)}  "
          f"wall={wall_ms} ms  embed={'yes' if args.embed else 'no'}")
    print(f"sort={args.sort}  top={args.top}")
    print('='*72)
    print(stats_buf.getvalue())


if __name__ == "__main__":
    main()
