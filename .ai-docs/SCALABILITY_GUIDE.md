# Scalability Guide
**Version:** 1.0.0
**Target Milestone:** Milestone 7 (Performance & Scalability)

## 1. Purpose
This document describes how FolderHash is expected to behave as workloads scale across multiple dimensions (file count, directory depth, hardware constraints). It outlines the theoretical limits of the architecture and defines fallback behaviors when limits are approached.

## 2. Workload Scaling Expectations

### 2.1 Small to Medium Folders (1 - 10,000 files)
- **Behavior:** Instantaneous directory traversal. Hashing completes within seconds.
- **Resource Usage:** Minimal. Entire dataset comfortably resides in L1/L2 CPU caches and RAM.
- **Bottlenecks:** None. UI rendering is the slowest component.

### 2.2 Large Folders (10,000 - 100,000 files)
- **Behavior:** Directory traversal takes ~1-3 seconds. The Producer-Consumer queue hits its maximum bounds (`io_queue_size`), applying backpressure to `os.walk`.
- **Resource Usage:** Memory footprint increases but plateaus at ~100MB due to streaming UI updates and fixed-size queues.
- **Bottlenecks:** CPU hashing throughput (on SSDs) or Disk Read throughput (on HDDs).

### 2.3 Very Large Folders (100,000 to Millions of files)
- **Behavior:** Continuous streaming. UI relies heavily on event throttling (10Hz) to prevent EventBus saturation. 
- **Resource Usage:** Memory remains flat for active hashing, but the *Results Table* (if held entirely in memory) will dictate maximum scale. Milestone 7 requires transitioning the Results Table to a lazy-loading model (e.g., SQLite backing store or chunked pagination).
- **Bottlenecks:** OS file handle exhaustion or GUI memory limits. 

### 2.4 Deep Directory Trees
- **Behavior:** Recursive descent via `os.walk`.
- **Resource Usage:** Python's call stack handles this efficiently. Symlink loop protection (inode tracking) ensures O(N) memory scaling relative to directory depth, not file count.
- **Bottlenecks:** Network file system latency when requesting directory inodes over SMB/NFS.

## 3. Hardware Scaling

### 3.1 Memory Scaling
- FolderHash is designed for **O(1) Memory Scaling** for active hashing (bounded by `max_workers` * `chunk_size`).
- **O(N) Memory Scaling** currently exists in the UI Results Table. Mitigating this is a primary focus for supporting millions of files.

### 3.2 CPU & Worker Scaling
- **Linear Scaling:** Hashing scales almost linearly with CPU cores up to the I/O bottleneck.
- **Diminishing Returns:** Once the disk's maximum Read MB/s is reached, adding more workers introduces context-switching overhead and disk thrashing, actively degrading performance.
- **Dynamic Worker Sizing:** The application defaults to `os.cpu_count()`, but users on physical HDDs should manually reduce workers to 1-2 to prevent mechanical thrashing.

## 4. Known Bottlenecks & Future Opportunities
1. **JSON Export:** Exporting a 1,000,000 file manifest via `json.dumps()` will cause a massive memory spike and multi-second UI freeze.
   - *Future Opportunity:* Implement a streaming JSON encoder (e.g., `ijson` or writing chunks manually).
2. **SQLite Integration:** The ultimate scalability solution is persisting the `ScanSession` directly to an on-disk SQLite database, meaning RAM usage never exceeds a few megabytes regardless of scan size.
