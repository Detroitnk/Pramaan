# Performance Test Plan
**Version:** 1.1.0
**Target Milestone:** Milestone 7 (Performance & Scalability)

## 1. Purpose
This document defines the testing strategy required to validate that the optimizations introduced in Milestone 7 meet the criteria defined in the `PERFORMANCE_SPECIFICATION.md` without introducing regressions in correctness or stability.

## 2. Test Categories

### 2.1 Unit Tests
- **Queue Bounds:** Validate that producer threads block when the `io_queue_size` limit is reached.
- **Worker Management:** Validate that `ThreadPoolExecutor` correctly limits active workers to `max_workers`.
- **Chunk Hashing:** Verify that hashing files in chunks produces identical cryptographic hashes to reading the entire file into memory.

### 2.2 Integration Tests
- **Event Throttling:** Ensure that `EventBus` progress updates are aggregated and emitted no faster than the `progress_throttle_ms` setting.
- **Cancellation Propagation:** Test that signaling a cancellation event halts the producer, flushes the queue, stops all workers, and returns a `CANCELLED` session state.

### 2.3 Stress & Load Tests
- **100k File Generation:** Use a mock file system or script to generate 100,000 empty files. Measure end-to-end scan completion time.
- **Memory Profiling (Memory Leaks):** Use `tracemalloc` to monitor memory usage during a continuous loop of 10 consecutive large scans. Ensure memory returns to baseline after garbage collection.
- **Large Export Load:** Force the system to export a 500,000-record manifest to JSON and CSV. Monitor for UI freezes exceeding 5 seconds.

### 2.4 Long-Duration Tests (Soak Testing)
- **Massive Disk Scan:** Run a full hash against an entire C:\ drive (or equivalent root partition containing >1M files). 
- Ensure the application does not crash, run out of memory, or drop file handles over a multi-hour run.

## 3. Feature-Specific Testing

### 3.1 Duplicate Detection
- **Setup:** Create 1,000 unique files and 9,000 duplicates (exact copies).
- **Test:** Validate that Phase 1 (size check) and Phase 2 (quick hash) correctly bypass full hashing for the 1,000 unique files, and properly identify the 9,000 duplicates. Measure time against brute-force baseline.

### 3.2 UI Responsiveness Testing
- **Test:** Run a heavy CPU-bound hashing workload. Simultaneously interact with the UI (scrolling tables, switching views, resizing the window). 
- **Validation:** Visual confirmation of no stuttering. Automated measurement of Qt Event Loop latency.

### 3.3 Thread Safety & Recovery
- **Test:** Abruptly delete files from the disk *while* they are queued for hashing.
- **Validation:** Workers must catch `FileNotFoundError` gracefully, mark the file as `ERROR` in the manifest, and continue without crashing the pool.

## 4. Benchmark Validation
- Post-implementation, all hardware profiles defined in `BENCHMARK_PLAN.md` must be executed.
- Results must be committed to the repository (e.g., `docs/benchmarks/m7_results.csv`) for future regression comparisons.
