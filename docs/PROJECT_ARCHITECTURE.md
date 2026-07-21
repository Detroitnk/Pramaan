# Project Architecture

**Version:** 1.0  
**Project:** Pramaan (FolderHash Desktop)

## 1. Purpose
This document defines the living architecture of the Pramaan desktop application. It acts as the canonical reference for module boundaries, major services, thread modeling, and signal flow.

## 2. Current Architecture

### 2.1 Module Boundaries
- **UI Layer (`app.ui`)**: Responsible purely for layout, rendering, and capturing user input. Strictly prohibited from accessing disk or parsing raw data directly.
- **Service Layer (`app.services`)**: The orchestration layer. Manages threading, file I/O, persistence, and external system integrations.
- **Model Layer (`app.models`)**: Immutable or strictly typed data structures representing the application state (e.g., `ExportHistoryEntry`, `ExportRequest`).

### 2.2 Major Services
- `ExportService`: Background thread orchestrator for generating PDF, DOCX, CSV, JSON, HTML, and TXT evidence reports.
- `ExportHistoryService`: Thread-safe persistence singleton managing the ledger of all past exports.
- `SessionCacheService`: In-memory state manager for active application scans.

## 3. Dependency Diagrams

```mermaid
flowchart TD
    UI[UI Views & Dialogs] --> |Injected via Constructor| Serv[Services]
    Serv --> |Instantiates & Mutates| Mod[Models]
    Mod --> |Serialized to| Disk[FileSystem]
    Serv --> |Emits Signals to| UI
```

## 4. Thread Model & Signal Flow
- **Main Thread (GUI):** Exclusively handles Qt event loop. Never blocks for >50ms.
- **Worker Threads:** Executed via `QThreadPool` and `QRunnable`.
- **Signal Integrity:** Cross-thread communication relies solely on Qt Signals and Slots. Mutating UI elements from background threads is a critical architectural violation.

## 5. Architecture Evolution & Future Notes
- **Phase 3 (History):** Expanding the UI to securely poll `ExportHistoryService` without violating separation of concerns.
- **Phase 4 (Refactoring):** Potential extraction of `FormatSelectorWidget` if `ExportDialog` complexity breaches maintainability thresholds.
