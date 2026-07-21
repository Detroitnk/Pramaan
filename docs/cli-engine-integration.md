# CLI Engine Integration

FolderHash Desktop reuses the FolderHash CLI engine (`folderhash/`) as a library. This document explains how the integration works.

## Engine Bundling

The `folderhash/` directory inside `folderhash-desktop/` is a **verbatim copy** of `folderhash-cli/folderhash/`. It is never modified by the Desktop project. Updates are performed by copying the latest version from the CLI project.

### Import Resolution

`main.py` sets up the import path:

1. **Priority 1 (Production):** The bundled `folderhash/` package beside `main.py`.
2. **Priority 2 (Development):** The sibling `folderhash-cli/` directory in the mono-repo.

This means developers can work on the engine in `folderhash-cli/` and see changes reflected in the Desktop app without copying files.

## What the Engine Provides

| Module | Used By Desktop |
|--------|----------------|
| `folderhash.algorithms` | `HashAlgorithm`, `build_default_registry()` — algorithm discovery |
| `folderhash.scanner` | `FolderScanner` — recursive file enumeration with exclude patterns |
| `folderhash.hasher` | `HashEngine` — file hashing with configurable chunk size |
| `folderhash.models` | `FileRecord`, `HashResult`, `FileStatus`, `ScanSummary` |
| `folderhash.sorting` | `sort_results()` — result ordering |
| `folderhash.config` | `APP_VERSION`, `DEFAULT_CHUNK_SIZE` |
| `folderhash.exceptions` | `FolderHashError`, `InvalidTargetError`, `AlgorithmNotFoundError` |
| `folderhash.utils` | `format_size()`, `format_duration()` — formatting helpers |

## How Scanning Works

The `DesktopScanService` wraps the engine:

```
User clicks "Start Scan"
    │
    ▼
ScanView validates input (folder, algorithms)
    │
    ▼
DesktopScanService.start_scan()
    │
    ├── Resolves algorithms via the engine registry
    ├── Creates a ScanSession
    └── Spawns a daemon worker thread
         │
         ▼
    Worker thread:
    1. Creates FolderScanner (engine) → enumerates files
    2. Creates HashEngine (engine) → hashes each file
    3. Emits ProgressEvents via EventBus → marshaled to UI thread
    4. Checks cancellation flag between files
    5. Sorts results via engine's sort_results()
    6. Emits completion event
```

## Algorithm Discovery

The `AlgorithmPicker` widget dynamically lists all algorithms from the engine registry:

```python
service.get_algorithm_names()  # → ["SHA224", "SHA256", ..., "MD5", "SHA1"]
```

No algorithm names are hard-coded in the Desktop UI. If the engine adds new algorithms, the Desktop app picks them up automatically.

## Version Tracking

- `folderhash.config.APP_VERSION` is imported into `app.constants.ENGINE_VERSION`.
- The Desktop version (`DESKTOP_VERSION = "1.0.0"`) is independent.
- Both versions are displayed in the About dialog and Dashboard.

## Error Propagation

Engine exceptions (`InvalidTargetError`, `FolderHashError`) are caught by the scan worker and surfaced as user-friendly error dialogs via the EventBus. Raw tracebacks are logged but never shown to the user.
