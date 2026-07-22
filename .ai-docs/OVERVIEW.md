# FolderHash Desktop - Project Overview
**Version:** 1.1.0

## 1. Purpose
FolderHash Desktop is a high-performance cross-platform desktop application designed to traverse directories and compute cryptographic hashes for files at massive scale. It provides cryptographic certainty for data integrity verification and deduplication tasks without requiring CLI expertise.

## 2. Target Audience
- Data Hoarders and Archivists
- System Administrators
- Media Professionals
- Software Developers

## 3. Key Differentiators
1. **Modern GUI**: Built on PySide6 with a bespoke, dynamically reactive design system.
2. **Speed**: (Upcoming Milestone 7) Multi-threaded core architecture designed to saturate NVMe I/O operations while keeping the UI thread perfectly responsive.
3. **Open Standards**: Outputs are standard JSON manifests, parseable by any compliant tool.
4. **Portability**: Capable of scanning deeply nested folders with millions of files via advanced memory management and streaming architectures.

## 4. Current State (Milestone 6 Complete)
The application has a fully integrated reactive Settings Framework (Milestone 6), propagating configuration changes safely via an EventBus to all view layers without tearing down widgets. The core scanning engine (FolderScanner) respects UI-configured exclusions, hidden file rules, and symlink directives.

## 5. Upcoming State (Milestone 7)
We are entering Milestone 7: Performance & Scalability.
The focus shifts from feature completeness to systemic optimization. The core scanning pipeline will transition from synchronous, single-threaded processing to an asynchronous Producer-Consumer queue backed by a ThreadPoolExecutor. This will dramatically increase `Files/sec` throughput and decrease overall latency.

---
*For architectural details, see `ARCHITECTURE.md` and `PERFORMANCE_ARCHITECTURE.md`.*
