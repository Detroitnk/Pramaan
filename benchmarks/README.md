# Export Engine v2 — Benchmarks & Profiling

Reusable scripts for measuring the PDF/DOCX export pipeline at scale. They
drive the **real** engine (`app/services/export/engine.py`) with synthetic,
deterministic datasets — no live scan or `ScanSession` required.

## Scripts

| Script | Purpose |
|---|---|
| `_synth.py` | Builds deterministic `ReportData` DTOs + aligned manifest dicts at any file count. Shared by all benchmarks. |
| `bench_export.py` | End-to-end throughput/memory/size/page-count benchmark for PDF & DOCX across dataset sizes. Writes `output/results.csv` + `output/results.md`. |
| `mem_profile.py` | Per-stage `tracemalloc` peak-memory profiler (Validate → Layout → Paginate → Render). Use to locate allocation hotspots. |

## Running

```bash
# Default sweep: 1k, 10k, 25k, 50k for both formats
python -m benchmarks.bench_export

# Custom sizes / single format / include 100k
python -m benchmarks.bench_export 1000 10000
python -m benchmarks.bench_export --formats pdf
python -m benchmarks.bench_export 1000 10000 25000 50000 --max 100000

# Per-stage memory profile at N files
python -m benchmarks.mem_profile 10000
```

## Methodology notes (why the numbers are honest)

- **Two-pass measurement.** `tracemalloc` instruments every allocation and
  inflates render time several-fold. `bench_export.py` therefore times one
  clean pass (no instrumentation) for `duration_ms` and runs a *separate*
  `tracemalloc` pass for `peak_memory_mb`. Reporting both from one
  instrumented pass would overstate duration.
- **Peak memory is process-wide**, measured by an outer tracemalloc window
  around the whole pipeline — comparable across PDF and DOCX regardless of
  each renderer's own opt-in profiling flag.
- **Output size includes the branded header logo** (`assets/branding/
  report_logo.png`, ~4 MB) which is embedded once per file and dominates
  small reports. It is a fixed cost, not proportional to the dataset.
- **Deterministic digests** mean a given size regenerates identically, so
  runs are directly comparable over time.

## Renderer memory-profiling flag

Set `PRAMAAN_EXPORT_MEMORY_PROFILE=1` to have the PDF renderer sample its own
peak memory via `tracemalloc` (reported in `ExportDiagnostics.peak_memory_mb`).
It is **off by default** so production exports never pay the instrumentation
cost.
