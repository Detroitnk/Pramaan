# FolderHash Desktop - Project Roadmap
**Version:** 1.1.0

## Completed Milestones

### Milestone 1-5: Foundational Architecture & Features
- Core PySide6 routing and UI scaffolding.
- Primary Views: Scan, Verify, Duplicate, Export, Settings.
- Custom ThemeManager (Dark/Light modes).
- `folderhash` CLI engine integration for base synchronous scanning.

### Milestone 6: Settings Framework & Stability
- Dynamic configuration via `DesktopConfig` and `ConfigService`.
- Real-time UI updates via `EventBus` (`config.updated`).
- Resolution of critical Widget Lifecycle regressions.
- Integration of `HistoryService` and advanced verification flags (`strict_verification`, `ignore_timestamps`).

## Current Focus

### Milestone 7: Performance & Scalability (Next)
- **Objective:** Convert synchronous single-thread processing to an asynchronous, heavily optimized Producer-Consumer thread pool.
- **Key Deliverables:**
  - `ThreadPoolExecutor` integration in `ScanWorker` and `VerificationWorker`.
  - Memory pagination / Lazy Loading for UI DataTables.
  - Multi-phase Duplicate Detection algorithm (Size -> 4K -> Full hash).
  - Throttled `EventBus` to prevent UI freezing during 1M+ file scans.
  - Comprehensive benchmarking framework.

## Future Milestones

### Milestone 8: Import/Export & Session Recovery
- Import and Export of `settings.json` schemas.
- SQLite-backed Session caching for crash recovery.
- Resuming interrupted scans.

### Milestone 9: Extensibility & Plugins
- Support for external hashing binaries (e.g., highly optimized C++ binaries or GPU-accelerated hashing via OpenCL).
- User-defined Export templates.

### Milestone 10: Production Release (v1.0)
- Installer compilation.
- Final QA, Security, and Code Audits.
