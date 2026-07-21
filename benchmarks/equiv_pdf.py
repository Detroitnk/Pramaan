"""Output-equivalence checker for the rl-accel PDF acceleration (P3).

Proving the C accelerator (`_rl_accel`) is behavior-preserving requires
comparing the pure-Python and C-accelerated code paths on *identical* input.
The accelerator binds at import time (``reportlab.lib.rl_accel`` does
``from _rl_accel import ...``), so old vs new cannot coexist in one process.
Instead this harness renders one fixed dataset in a subprocess and emits a
stable fingerprint of the PDF's *page content streams*; the caller runs it
twice (accelerator blocked vs active) and compares fingerprints.

Two sources of legitimate per-run difference are neutralized:
  * The footer carries a wall-clock timestamp -> ``design.footer_text`` is
    monkeypatched to a constant.
  * ``ReportData.generated_at_iso`` etc. are fixed by using a frozen dataset.

We compare *decompressed* page content streams (via pikepdf), not raw file
bytes: the PDF's /ID and CreationDate metadata always differ per run, but the
drawn content is what "appearance" means. Byte-identical content streams across
the two runs proves the accelerator only changes speed, not output.

Usage (single run, prints one fingerprint line):
    python -m benchmarks.equiv_pdf <n_files> <tag>
    # with accelerator blocked:
    #   set a sitecustomize / -X importtime is not enough; caller blocks via
    #   a fake module path (see run_equiv_pdf below).
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

OUTPUT_DIR = Path(__file__).resolve().parent / "output"

_FROZEN_FOOTER = "Generated: 2026-07-19 00:00:00 UTC"


def _fingerprint(dest: Path) -> str:
    """SHA-256 over each page's decompressed content stream, in order."""
    import pikepdf

    h = hashlib.sha256()
    with pikepdf.open(str(dest)) as pdf:
        h.update(str(len(pdf.pages)).encode())
        for page in pdf.pages:
            data = page.obj.Contents.read_bytes()
            h.update(hashlib.sha256(data).digest())
    return h.hexdigest()


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    tag = sys.argv[2] if len(sys.argv) > 2 else "run"

    # Freeze the only wall-clock input BEFORE importing the renderer.
    from app.services.export import design
    design.footer_text = lambda _iso=None: _FROZEN_FOOTER

    from benchmarks._synth import make_report_data
    from app.services.export.theme import LIGHT_THEME
    from app.services.export.validator import ReportValidator
    from app.services.export.layout.engine import LayoutEngine
    from app.services.export.layout.pagination import (
        PaginationEngine, RenderingContext, PageDimensions, MarginDefinitions,
    )
    from app.services.export.renderers.pdf_renderer import PdfRenderer

    # Report which rl_accel path is live so the caller can trust the compare.
    from reportlab.lib import rl_accel
    accel_mod = getattr(rl_accel.asciiBase85Encode, "__module__", "?")

    import dataclasses
    # Freeze the one data-side wall-clock field that reaches the drawn content
    # (the overview "Export Generated" row). scan_started/completed are already
    # fixed constants in the synth; the manifest's generated_at only affects the
    # embedded attachment, not the rendered page content streams compared here.
    data = dataclasses.replace(
        make_report_data(n), generated_at_iso="2026-07-19T00:00:00+00:00"
    )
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
    pages = PaginationEngine().paginate(blocks, context)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    dest = OUTPUT_DIR / f"equiv_pdf_{tag}_{n}.pdf"
    if dest.exists():
        dest.unlink()
    PdfRenderer().render(pages, dest, context)

    print(f"EQUIVPDF tag={tag} n={n} pages={len(pages)} "
          f"accel_module={accel_mod} fingerprint={_fingerprint(dest)}")


if __name__ == "__main__":
    main()
