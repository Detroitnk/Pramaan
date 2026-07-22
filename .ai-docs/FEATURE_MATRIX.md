# Feature Matrix
**Version:** 1.1.0

This document tracks the completeness of major feature groups.

| Feature Area | Sub-Feature | Status | Notes |
| :--- | :--- | :--- | :--- |
| **Core UI** | Theme Manager | Completed | Fully reactive dark/light toggle. |
| | Dynamic Typography | Completed | `font_size` boundaries fixed. |
| | History / Clear History | Completed | Wired into `HistoryService`. |
| **Scan (M7 Pending)** | Basic Traversal | Completed | Synchronous via `os.walk`. |
| | Exclusions & Hidden Files | Completed | Configurable via Settings. |
| | Symlink Protection | Completed | Inode loop tracking enabled. |
| | Completion Hub | Completed | Stateful post-scan routing (Export/Verify). |
| | **Multi-threaded Hashing** | **Planned (M7)** | Requires Worker Pool architecture. |
| | **Memory Pagination** | **Planned (M7)** | Requires lazy-loading `DataTable`. |
| **Export** | JSON/CSV Output | Completed | Fully functional. |
| | **Streaming Serialization** | **Planned (M7)** | Prevents UI lockups on huge exports. |
| **Verification** | Strict / Ignore Timestamps | Completed | Integrated in M6. |
| | Valid/Error Detection | Completed | |
| | **Performance Alignment** | **Planned (M7)** | Needs parallel hashing parity with Scan. |
| **Duplicate** | Exact Match Detection | Completed | Base algorithmic implementation. |
| | **Heuristic Pruning** | **Planned (M7)** | 3-phase optimization (Size -> 4K -> Full). |
| **Settings** | UI Integration | Completed | |
| | EventBus Propagation | Completed | |
| | Import/Export Schema | Planned | Targeted for future milestone. |
