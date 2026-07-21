# Performance Architecture
**Version:** 1.0.0
**Target Milestone:** Milestone 7 (Performance & Scalability)

## 1. Purpose
This document defines the architectural strategy and philosophy for optimizing FolderHash Desktop in Milestone 7. It serves as the master reference for how performance is achieved, maintained, and scaled across the application's core subsystems without compromising accuracy or stability.

## 2. Performance Philosophy
1. **Never block the UI Thread:** The main thread must remain fluid (60fps) regardless of backend load.
2. **Predictable Memory Bounds:** Memory consumption must not scale linearly with file size or file count. We employ streaming, chunking, and pagination.
3. **Fail Gracefully:** High load should result in backpressure or degradation of non-critical features, not application crashes.
4. **Data-Driven Optimization:** Optimizations must be justified by benchmarks (defined in `BENCHMARK_PLAN.md`).

## 3. Current vs. Planned Scan Pipeline

### 3.1 Current Scan Pipeline (Milestone 1-6)
Currently, `ScanWorker` reads directories and hashes files synchronously in a single background thread. 
- **Bottleneck:** I/O waits (disk reads) block CPU processing (hashing). CPU processing blocks I/O.
- **Memory:** Results are accumulated entirely in memory before being rendered.

```mermaid
flowchart TD
    UI[UI Thread] -->|Start| W[ScanWorker Thread]
    W --> IO[Read File Chunk]
    IO --> CPU[Hash Chunk]
    CPU --> IO
    CPU -->|Progress Event| UI
```

### 3.2 Planned Optimized Scan Pipeline (Milestone 7)
The planned pipeline decouples I/O from CPU hashing using a Producer-Consumer pattern with a thread pool.

```mermaid
flowchart TD
    UI[UI Thread] -->|Start| M[Scan Manager]
    M --> P[Producer: Directory Walker]
    P --> Q[Task Queue]
    Q --> W1[Hash Worker 1]
    Q --> W2[Hash Worker 2]
    Q --> Wn[Hash Worker N]
    W1 --> A[Aggregator]
    W2 --> A
    Wn --> A
    A -->|Throttled Progress| UI
```

## 4. Subsystem Architectures

### 4.1 Threading & Worker Pool Design
- **Architecture:** ThreadPoolExecutor for CPU-bound hashing tasks.
- **Concurrency Limit:** Default to `min(32, os.cpu_count() + 4)` for hashing. 
- **Queue Management:** Bounded `queue.Queue` to apply backpressure to the directory walker. If the queue is full, the walker pauses, preventing Out-Of-Memory (OOM) errors on large directories.

### 4.2 Lazy Loading Architecture (UI)
- Data tables (`QTableView`) must implement a `QAbstractTableModel` that supports lazy loading and pagination. 
- Only visible rows (plus a buffer) are instantiated as Qt widgets or drawn to the screen.

### 4.3 Duplicate Detection Optimization
- **Phase 1 (Filter):** Group files by size. Only files with matching sizes are hashed.
- **Phase 2 (Quick Hash):** Hash the first 4KB of potential duplicates.
- **Phase 3 (Full Hash):** Only fully hash files that match in Phase 1 and Phase 2.

### 4.4 Memory Management & Session Cache
- **ScanSession:** Results are streamed to disk (e.g., SQLite or chunked JSON files) during the scan, maintaining only summary statistics and the current page in RAM.
- **Export/Verify:** Operate in chunks. Files are processed in 8MB default chunks to ensure RAM usage remains flat even when hashing 100GB files.

### 4.5 Cancellation Architecture
- **Strategy:** Cooperative cancellation via `threading.Event`.
- **Implementation:** Every worker checks `cancel_event.is_set()` before processing the next chunk.
- **Latency Target:** Cancellation must take effect within 100ms.

## 5. Future Extensibility
- **GPU Acceleration:** Future milestones may introduce OpenCL/CUDA acceleration for hashing algorithms like SHA-256 using pyopencl, slotting cleanly into the Hash Worker layer.
- **Distributed Scanning:** The queue architecture permits network-based workers for massive NAS drives.

---
*See `PERFORMANCE_SPECIFICATION.md` for exact metrics and `SCALABILITY_GUIDE.md` for scaling behaviors.*
