# Architecture Summary

FolderHash Desktop is a professional Windows desktop application for digital-forensics file integrity. It is a **presentation layer** over the zero-dependency FolderHash CLI engine.

## Layer Diagram

```
┌─────────────────────────────────────────────┐
│  Platform Layer                              │
│  (paths, DPI, native dialogs, resources)    │
├─────────────────────────────────────────────┤
│  UI Layer (PySide6)                          │
│  (MainWindow, Views, Components, Dialogs,   │
│   Themes, Icons)                             │
├─────────────────────────────────────────────┤
│  Service Layer                               │
│  (EventBus, ConfigService,                  │
│   DesktopScanService)                        │
├─────────────────────────────────────────────┤
│  Engine Layer (bundled folderhash/)           │
│  (Scanner, HashEngine, Algorithms,          │
│   Exporters, Models)                         │
└─────────────────────────────────────────────┘
```

Dependencies are **strictly one-directional**: each layer may only depend on the layer(s) below it. The UI never imports the engine directly; it goes through services.

## Key Design Decisions

### Framework: PySide6 (Qt for Python)

Chosen for native Windows appearance, excellent table widget (`QTableView` + virtual model), first-class high-DPI support, mature threading (`QTimer`/signals/slots), and well-documented PyInstaller packaging.

### Engine Integration

The CLI engine (`folderhash/`) is bundled as a Python package — a verbatim copy of `folderhash-cli/folderhash/`. It is imported as a library, never forked or modified. All hashing, scanning, and algorithm logic lives in the engine.

### Threading Model

- **One scan worker thread** (daemon) runs hashing off the UI thread.
- **EventBus** marshals events to the UI thread via `QTimer.singleShot(0, func)`.
- **Cooperative cancellation** is checked between files (no `Thread.kill`).
- **ScanSession** provides thread-safe progress counters guarded by a lock.

### Configuration

- Persisted as `config.json` in `%APPDATA%/FolderHash` (or `./data` in portable mode).
- Atomic writes via temp-file + `os.replace`.
- Corrupt configs are quarantined (`.corrupt`) and recovered from `.bak`.
- All values are validated/clamped on load.

### Theme System

Themes are pure data (color tokens, typography, spacing) compiled into Qt stylesheets at runtime. Dark and light themes are defined; switching requires no restart.

## Error Handling

Errors follow a three-part structure: what happened, why (detail), and what to do next. Raw tracebacks go to the log file, never to the user. A global exception handler catches unhandled exceptions, writes a crash report, and shows a dialog.

## Data Directories

| Data | Installed Mode | Portable Mode |
|------|---------------|---------------|
| Config | `%APPDATA%/FolderHash/config.json` | `./data/config.json` |
| Logs | `%APPDATA%/FolderHash/logs/` | `./data/logs/` |
| Sessions | `%APPDATA%/FolderHash/sessions/` | `./data/sessions/` |
| Temp | `%LOCALAPPDATA%/FolderHash/temp/` | `./data/temp/` |
| Crash | `%APPDATA%/FolderHash/crash/` | `./data/crash/` |
