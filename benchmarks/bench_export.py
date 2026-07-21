"""Repeatable large-dataset benchmark for the Export Engine v2.

Drives the REAL pipeline end-to-end via ``ExportService.export`` (engine.py):
Validate -> Layout -> Paginate -> Render -> Integrity -> Manifest embed,
for both PDF and DOCX, across synthetic datasets of increasing size.

For each run it records:
    * export duration (ms)              -- wall clock of the full pipeline
    * peak memory (MB)                  -- process-wide, via tracemalloc
    * output size (bytes)               -- final file on disk (post-embed)
    * page count                        -- pages_generated from diagnostics
    * warnings / errors                 -- from diagnostics

Peak memory here is measured by the BENCHMARK (an outer tracemalloc window
around the whole pipeline), independent of the renderer's own opt-in
profiling, so numbers are comparable across PDF and DOCX.

Usage:
    python -m benchmarks.bench_export                  # default sizes
    python -m benchmarks.bench_export 1000 10000       # custom sizes
    python -m benchmarks.bench_export --formats pdf    # one format
    python -m benchmarks.bench_export --max 100000     # include 100k

Results are printed as a table and written to benchmarks/output/results.csv
and benchmarks/output/results.md.
"""
from __future__ import annotations

import argparse
import csv
import gc
import sys
import time
import tracemalloc
from dataclasses import dataclass, asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmarks._synth import make_report_data  # noqa: E402
from app.services.export.engine import ExportService  # noqa: E402

DEFAULT_SIZES = [1_000, 10_000, 25_000, 50_000]
OUTPUT_DIR = Path(__file__).resolve().parent / "output"


@dataclass
class BenchRow:
    format: str
    n_files: int
    duration_ms: int
    peak_memory_mb: float
    output_bytes: int
    output_mb: float
    pages: int
    file_count: int
    hash_count: int
    n_warnings: int
    n_errors: int
    success: bool


def _run_one(fmt: str, n: int, out_dir: Path) -> BenchRow:
    """Run the full engine pipeline for *fmt* at *n* files.

    Two passes, because tracemalloc itself inflates render time several-fold
    (the very overhead Priority 1 removed from the production path):
      * timed pass  -- no tracemalloc, gives representative duration_ms
      * memory pass -- tracemalloc on, gives accurate peak_memory_mb
    Reporting both from a single instrumented pass would overstate duration.
    """
    ext = "pdf" if fmt == "pdf" else "docx"
    destination = out_dir / f"bench_{n}.{ext}"

    # --- Pass 1: timed (clean, no instrumentation) ---
    data = make_report_data(n)
    engine = ExportService()
    gc.collect()
    start = time.monotonic()
    result, diag = engine.export(data, destination, fmt)
    duration_ms = int((time.monotonic() - start) * 1000)
    size = destination.stat().st_size if destination.exists() else 0
    del data, engine
    gc.collect()

    # --- Pass 2: memory (tracemalloc window over the whole pipeline) ---
    data = make_report_data(n)
    engine = ExportService()
    gc.collect()
    tracemalloc.start()
    engine.export(data, destination, fmt)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    del data, engine
    gc.collect()
    return BenchRow(
        format=fmt.upper(),
        n_files=n,
        duration_ms=duration_ms,
        peak_memory_mb=round(peak / (1024 * 1024), 2),
        output_bytes=size,
        output_mb=round(size / (1024 * 1024), 2),
        pages=diag.pages_generated,
        file_count=result.file_count,
        hash_count=diag.hash_count,
        n_warnings=len(diag.warnings),
        n_errors=len(diag.errors),
        success=result.success,
    )


def run(sizes: list[int], formats: list[str]) -> list[BenchRow]:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rows: list[BenchRow] = []
    for n in sizes:
        for fmt in formats:
            print(f"[bench] {fmt.upper():<4} {n:>7,} files ... ", end="", flush=True)
            try:
                row = _run_one(fmt, n, OUTPUT_DIR)
                rows.append(row)
                _write_reports(rows)  # incremental: survive a mid-sweep kill
                print(
                    f"{row.duration_ms:>7} ms  "
                    f"{row.peak_memory_mb:>8} MB peak  "
                    f"{row.output_mb:>7} MB  "
                    f"{row.pages:>6} pages  "
                    f"warn={row.n_warnings} err={row.n_errors}"
                )
            except Exception as exc:  # record the failure, keep going
                print(f"FAILED: {type(exc).__name__}: {exc}")
                rows.append(BenchRow(
                    format=fmt.upper(), n_files=n, duration_ms=0,
                    peak_memory_mb=0.0, output_bytes=0, output_mb=0.0,
                    pages=0, file_count=0, hash_count=0,
                    n_warnings=0, n_errors=1, success=False,
                ))
    return rows


def _write_reports(rows: list[BenchRow], announce: bool = False) -> None:
    csv_path = OUTPUT_DIR / "results.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(asdict(rows[0]).keys()))
        writer.writeheader()
        for r in rows:
            writer.writerow(asdict(r))

    md_path = OUTPUT_DIR / "results.md"
    cols = ["format", "n_files", "duration_ms", "peak_memory_mb",
            "output_mb", "pages", "hash_count", "n_warnings", "n_errors", "success"]
    with md_path.open("w", encoding="utf-8") as fh:
        fh.write("| " + " | ".join(cols) + " |\n")
        fh.write("|" + "|".join(["---"] * len(cols)) + "|\n")
        for r in rows:
            d = asdict(r)
            fh.write("| " + " | ".join(str(d[c]) for c in cols) + " |\n")

    if announce:
        print(f"\nWrote {csv_path}")
        print(f"Wrote {md_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Export Engine v2 benchmark")
    parser.add_argument("sizes", nargs="*", type=int, help="dataset sizes")
    parser.add_argument("--formats", default="pdf,docx",
                        help="comma-separated: pdf,docx")
    parser.add_argument("--max", type=int, default=None,
                        help="append an extra large size (e.g. 100000)")
    args = parser.parse_args()

    sizes = args.sizes or list(DEFAULT_SIZES)
    if args.max:
        sizes.append(args.max)
    formats = [f.strip().lower() for f in args.formats.split(",") if f.strip()]

    print(f"Sizes: {sizes}   Formats: {formats}\n")
    rows = run(sizes, formats)
    if rows:
        _write_reports(rows, announce=True)


if __name__ == "__main__":
    main()
