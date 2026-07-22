# Performance Specification
**Version:** 1.1.0
**Target Milestone:** Milestone 7 (Performance & Scalability)

## 1. Purpose
This document defines the strict, measurable performance requirements and configuration limits for FolderHash Desktop. All engineering work in Milestone 7 must be validated against these targets.

## 2. Global Performance Targets

### 2.1 Application Lifecycle
- **Startup Time (Cold):** < 1.5 seconds (from executable launch to interactive UI).
- **Startup Time (Warm):** < 0.8 seconds.
- **Max UI Blocking Time:** 16ms (to maintain 60 FPS UI fluidity).
- **Cancellation Latency:** < 100ms from button click to worker cessation.

### 2.2 Memory Limits
- **Idle Memory Footprint:** < 100 MB.
- **Peak Scanning Memory (1k files):** < 150 MB.
- **Peak Scanning Memory (100k files):** < 300 MB (via pagination/streaming).
- **Export Verification Memory:** Flat utilization, bounded to chunk sizes + manifest metadata (< 200 MB).

### 2.3 CPU Utilization Expectations
- **UI Thread:** < 5% utilization.
- **Worker Threads (Scanning):** Scales to 100% of available cores during hash generation.
- **Throttled State:** Configurable to restrict worker count to preserve system responsiveness for background operation.

## 3. Subsystem Targets

### 3.1 Scanning & Hashing Throughput
*Measured on NVMe SSD with MD5/SHA256*
- **File Read Throughput:** > 1.5 GB/s (I/O limit).
- **Small File Hashing (< 100KB):** > 5,000 files/sec.
- **Large File Hashing:** > 500 MB/s per core.
- **Progress Update Frequency:** Throttled to 10 Hz (10 updates per second) to prevent EventBus saturation.

### 3.2 Duplicate Detection
- **Initial Size Filtering (100k files):** < 500ms.
- **Quick Hash Phase (4KB):** > 10,000 files/sec.
- **Target Overall Duration:** 80% faster than full-hash brute-force comparison.

### 3.3 Export & Verification
- **Export Generation (100k records):** < 3 seconds (JSON serialization limit).
- **Verification Setup Time:** < 1 second.
- **Verification Throughput:** Equivalent to base scanning targets.

## 4. Configuration Tuning Parameters

These parameters control the performance envelope and should be exposed to advanced users or tuned automatically based on hardware.

### `chunk_size`
- **Purpose:** Controls how much data is read into memory at once during hashing.
- **Default:** `8192` (8 KB) - Standard Python chunk size. *Recommendation for M7: 65536 (64 KB) or 1048576 (1 MB).*
- **Allowed Values:** `4096` to `16777216` (16 MB).
- **Validation Rules:** Must be a power of 2.
- **Performance Impact:** Larger chunks improve sequential read throughput but increase RAM footprint slightly.

### `max_workers`
- **Purpose:** Determines the size of the hashing thread pool.
- **Default:** `os.cpu_count()`
- **Allowed Values:** `1` to `64`.
- **Validation Rules:** Integer > 0.
- **Performance Impact:** Higher values saturate CPU on SSDs but can cause extreme disk thrashing (I/O wait) on HDDs.

### `io_queue_size`
- **Purpose:** Binds the size of the producer-consumer queue to prevent OOM.
- **Default:** `10000`
- **Allowed Values:** `100` to `100000`.
- **Validation Rules:** Integer > 0.
- **Performance Impact:** Too small = worker starvation. Too large = memory bloat when reading deep directories faster than hashing completes.

### `progress_throttle_ms`
- **Purpose:** Limits how often UI progress events are emitted.
- **Default:** `100` (ms)
- **Allowed Values:** `16` to `1000`.
- **Validation Rules:** Integer > 0.
- **Performance Impact:** Extremely frequent updates flood the Qt Event loop and cause massive UI lag.
