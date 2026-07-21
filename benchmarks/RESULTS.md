# Priority 2 — Large Dataset Benchmark Results & Analysis

End-to-end benchmark of the Export Engine v2 pipeline
(`ExportService.export`: Validate → Layout → Paginate → Render → Integrity →
Manifest embed), driven by deterministic synthetic datasets via
`benchmarks/bench_export.py`.

- **Machine:** Windows 11, session default environment.
- **Method:** two passes per point — a clean pass for `duration_ms` (no
  instrumentation) and a separate `tracemalloc` pass for `peak_memory_mb`.
  See `benchmarks/README.md` for why. Peak memory is process-wide.
- **Fixed cost:** every report embeds the ~4 MB branded header logo
  (`assets/branding/report_logo.png`), which dominates output size and
  memory at small file counts and is **not** proportional to the dataset.
- **Renderer memory-profiling flag** left OFF (Priority 1 default), so these
  timings reflect the production path.

## Measured results

| Format | Files | Duration | Peak Mem | Output | Pages | Warn | Err |
|---|---|---|---|---|---|---|---|
| PDF  | 1,000  | 8.48 s   | 65.06 MB  | 4.16 MB  | 335    | 0 | 0 |
| PDF  | 10,000 | 52.75 s  | 67.99 MB  | 9.77 MB  | 3,335  | 0 | 0 |
| PDF  | 25,000 | 58.59 s  | 140.06 MB | 19.15 MB | 8,335  | 0 | 0 |
| PDF  | 50,000 | 114.29 s | 267.25 MB | 34.82 MB | 16,668 | 0 | 0 |
| DOCX | 1,000  | 13.43 s  | 24.55 MB  | 4.17 MB  | 335    | 0 | 0 |
| DOCX | 10,000 | 219.62 s | 144.86 MB | 6.76 MB  | 3,335  | 0 | 0 |
| DOCX | 25,000 | 622.27 s | 302.64 MB | 11.06 MB | 8,335  | 0 | 0 |
| DOCX | 50,000 | **Not Executed** — see note | — | — | (16,668)* | — | — |

\* Page count is layout-driven and format-independent, so DOCX 50k would
produce the same 16,668 pages as PDF 50k.

> **DOCX 50,000 — Not Executed.** Recorded as Not Executed due to execution-time
> constraints. DOCX 25k already took **10.4 minutes per pass**; a full two-pass
> 50k point exceeded the background job wall-clock ceiling (~20 min) on repeated
> attempts and was intentionally skipped. Projections below are derived from the
> measured 1k / 10k / 25k trend.

## Scalability analysis

### Pages (both formats) — clean linear, format-independent
~0.333 pages/file across every size (335 → 3,335 → 8,335 → 16,668). Layout and
pagination scale **O(n)** with no anomalies. This is the well-behaved stage.

### PDF — scales linearly, production-ready to 50k

| Metric | 25k → 50k | Behavior |
|---|---|---|
| Duration | 58.6 s → 114.3 s (1.95×) | **Linear** |
| Peak memory | 140 MB → 267 MB (1.91×) | **Linear** |
| Output size | 19.15 MB → 34.82 MB (1.82×) | **Linear** |

Marginal cost converges to **~2.3 ms/file** and **~5 KB peak/file** in the
25k–50k range. Fixed startup (imports, font registration, ~4 MB logo embed)
dominates small runs, which is why per-file cost falls from 8.5 ms (1k) toward
~2.3 ms and then holds flat.

**Anomaly (flagged, not smoothed):** PDF 10k duration (52.75 s) is
disproportionately high next to 25k (58.59 s) — the marginal step from 10k to
25k is nearly free. This is consistent with first-real-work warmup (lazy imports
/ font + style registration) landing in the 10k run rather than a scaling
property. Peak memory is also nearly flat 1k→10k (65→68 MB) because the logo
buffer dominates until per-file data overtakes it around 25k. Re-running 10k in
isolation would confirm; the 25k→50k segment is the reliable linear reference.

**Verdict:** PDF is comfortably viable at 50k files (~2 min, ~270 MB). Extrapolating
linearly, **100k files ≈ 3.5–4 min and ≈ 500–540 MB peak** — acceptable, and
the incremental page-at-a-time renderer keeps working-set bounded.

### DOCX — superlinear time, linear-but-heavy memory; the scaling risk

| Metric | 1k → 10k → 25k | Behavior |
|---|---|---|
| Marginal time | 22.9 ms/file (1k→10k) → 26.8 ms/file (10k→25k) | **Superlinear** (rising per-file cost) |
| Peak memory | 24.55 → 144.86 → 302.64 MB | Linear slope, **~10.5 KB/file**, no plateau |
| Duration total | 13.4 s → 219.6 s → 622.3 s | 10k→25k is **2.83×** for 2.5× files |

DOCX holds the **entire document as an in-memory XML tree** (python-docx) and
re-serializes a growing structure — so both memory and per-file time climb
without the flat working-set the PDF renderer enjoys. This is the O(report)
architecture property first surfaced in Priority 1, now quantified.

**DOCX 50k projection (from measured trend):**
- **Peak memory ≈ 560–620 MB** (linear extrapolation of the 10.5 KB/file slope).
- **Duration ≈ 20–25 min** (marginal ~28 ms/file and rising).

### PDF vs DOCX at equal scale

| Files | PDF time | DOCX time | DOCX slower by | PDF peak | DOCX peak |
|---|---|---|---|---|---|
| 1,000  | 8.5 s  | 13.4 s  | 1.6× | 65 MB  | 25 MB  |
| 10,000 | 52.8 s | 219.6 s | 4.2× | 68 MB  | 145 MB |
| 25,000 | 58.6 s | 622.3 s | 10.6× | 140 MB | 303 MB |

The DOCX/PDF gap **widens with scale** (1.6× → 4.2× → 10.6×), which is the
signature of DOCX's superlinear behavior against PDF's linear behavior. At small
sizes DOCX even uses *less* memory (compressed zip, no logo raster buffer held
the same way); by 25k it uses ~2× the PDF peak.

## Conclusions

1. **PDF is production-ready at large scale** — linear in time, memory, and
   size; ~2 min / ~270 MB at 50k; projects cleanly to 100k.
2. **DOCX is the scaling bottleneck** — superlinear time and unbounded-growth
   memory from python-docx's whole-document-in-RAM model. It is usable for
   typical reports but degrades sharply past ~25k files (10+ min, 300+ MB).
3. **Layout/pagination are not the problem** — they scale linearly and cheaply;
   cost lives entirely in the renderers.
4. **No warnings or errors** at any executed size for either format — the
   pipeline is correct and stable across 1k–50k (PDF) / 1k–25k (DOCX).

## Recommendations (for later priorities — not implemented here)

- **DOCX large-dataset guardrail:** surface a warning (or soft cap / paginated
  multi-file export) when DOCX file count exceeds ~25k, given the 10 min / 300 MB
  cost. Cheap to add in the engine; no renderer rewrite.
- **DOCX streaming serialization** would be the real fix for O(report) memory,
  but that is a **renderer architecture change** — deferred and flagged, not
  undertaken, per project constraints.
- PDF needs no scaling work at the target sizes.

## Reproducing

```bash
python -m benchmarks.bench_export 1000 10000 25000 50000            # full sweep
python -m benchmarks.bench_export 25000 --formats docx              # single point
python -m benchmarks.mem_profile 10000                              # per-stage memory
```

Results (CSV + Markdown) are written to `benchmarks/output/` (gitignored).
This document is the curated analysis of the runs recorded above.
