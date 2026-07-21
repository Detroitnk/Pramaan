# Milestone 6 Baseline Benchmark Results
**Version:** 1.0.0
**Date:** 2026-07-17

## 1. Executive Summary
This document records the performance baseline for the FolderHash Engine before any Milestone 7 (Performance & Scalability) concurrency enhancements are introduced.

The measurements were collected using a headless Python script (`tests/benchmarks/benchmark_m6_baseline.py`) executing the synchronous `FolderScanner` and `HashEngine`.

## 2. Methodology
- **Dataset:** 1,000 files
- **File Size:** 4 KB (4096 bytes) each
- **Algorithm:** SHA256
- **Chunk Size:** 8192 bytes
- **Engine Setup:** Single-threaded, synchronous generator pipeline.

## 3. Results

| Metric | Result | Notes |
| :--- | :--- | :--- |
| **Elapsed Time** | `0.3264` seconds | Includes traversing and hashing. |
| **Files Processed** | `1000` files | Total 100% processed. |
| **Throughput (Files/sec)** | `3064.16` files/sec | The primary benchmark target for small-file optimization. |
| **Throughput (MB/s)** | `11.97` MB/s | I/O limited by single-thread sequential reads of tiny files. |
| **Peak Memory Usage** | `2.73` MB | Baseline for `tracemalloc`. Shows good memory stability. |

## 4. Engineering Board Analysis
The current synchronous architecture is CPU-bound on generating file handles and sequential hashing. A throughput of ~3,000 files/sec is acceptable for small operations but will cause noticeable UI blocking and multi-minute delays on 100,000+ file datasets. 

The low peak memory (2.73 MB) confirms that the generator-based pipeline successfully prevents memory bloat during *headless* operations. The memory bottleneck in the full application currently exists in the `DataTable` rendering, not the core hashing loop.

## 5. Next Steps
Proceed to **Phase 2: Worker Pool Foundation** to begin decoupling I/O traversal from CPU hashing.
