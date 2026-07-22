# Benchmark Plan
**Version:** 1.1.0
**Target Milestone:** Milestone 7 (Performance & Scalability)

## 1. Benchmark Objectives
The objective of this benchmark plan is to empirically measure the performance improvements of Milestone 7 against the Milestone 6 baseline. We aim to identify I/O bottlenecks, CPU utilization caps, and memory leaks under various real-world conditions.

## 2. Hardware Profiles
To ensure FolderHash performs well across all user environments, benchmarks must be executed across the following profiles:

1. **High-End Workstation:** NVMe Gen4 SSD, 16+ Core CPU, 32GB+ RAM. (Tests CPU/ThreadPool saturation limits).
2. **Mid-Range PC:** SATA SSD, 4-8 Core CPU, 16GB RAM. (Standard baseline).
3. **Low-End PC:** HDD or eMMC, 2 Core CPU, 4GB RAM. (Tests I/O thrashing and memory constraints).
4. **External USB Storage:** USB 3.0 HDD/Flash Drive. (Tests extreme I/O bottleneck handling).
5. **Network Drive:** SMB/NFS share over Wi-Fi/Gigabit Ethernet. (Tests high-latency I/O handling).

## 3. Benchmark Datasets
Data generators or real-world equivalents should be used to test specific filesystem traits:

*   **1k files:** Baseline correctness test.
*   **10k files:** Standard operational benchmark.
*   **100k files:** Stress test for memory accumulation and UI rendering.
*   **500k files:** Extreme stress test for garbage collection and SQLite/disk streaming limits.
*   **Mixed file sizes:** Realistic usage (kb text files + GB video files).
*   **Large media collections:** Few files, huge sizes (e.g., 50 x 2GB files). Tests `chunk_size` throughput.
*   **Millions of tiny files:** Tests directory traversal (inode reading) and OS file-handle limits (node modules/virtual environments).

## 4. Metrics Collected
For every run, the following metrics must be recorded:
*   **Files/sec:** Number of files processed per second.
*   **MB/sec:** Megabytes hashed per second.
*   **Peak RAM usage:** Maximum MB consumed during the session.
*   **CPU usage:** Average % utilization across all cores.
*   **Disk throughput:** MB/s Read operations at the OS level.
*   **Startup time:** ms to interactive UI.
*   **Export duration:** seconds to write 100k manifest.
*   **Verification duration:** seconds to verify 100k manifest.
*   **Duplicate detection duration:** seconds to identify duplicates.
*   **Cancellation latency:** ms from request to complete worker halt.

## 5. Benchmark Result Templates

### 5.1 Throughput Benchmark Template
| Dataset | Profile | M6 Files/sec | M7 Files/sec | M6 MB/s | M7 MB/s | Delta (%) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 10k Mixed | High-End | | | | | |
| 10k Mixed | Low-End | | | | | |
| 100k Tiny | Mid-Range | | | | | |

### 5.2 Resource Benchmark Template
| Dataset | Profile | Peak RAM (MB) | Avg CPU (%) | Max UI Lag (ms) | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 500k files | Mid-Range | | | | |
| 50x 2GB media | External USB | | | | |

## 6. Acceptance Criteria
- M7 must demonstrate a > 200% increase in `Files/sec` on High-End profiles compared to M6.
- M7 must maintain a Peak RAM usage < 300MB on the 500k dataset.
- UI Lag must never exceed 50ms during any test.
