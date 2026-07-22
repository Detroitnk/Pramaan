# Release Notes — v1.1.0

**Release date:** July 2026
**Desktop version:** 1.1.0
**CLI engine version:** 1.1.0

## Summary

This is the first release of FolderHash Desktop — a professional Windows desktop application for digital-forensics file integrity. Version 1.1.0 delivers the **Folder Hash Scan** feature as a complete, polished experience.

## Features

### Folder Hash Scan
- Select a folder via the native file picker or drag-and-drop from the file manager.
- Choose from 14 hash algorithms across five families (SHA-2, SHA-3, BLAKE2, Checksums, Legacy).
- Live progress visualization: current file, file count, byte count, elapsed time, ETA, and throughput.
- Results displayed in a searchable, sortable table with color-coded status indicators.
- Cancel a running scan at any time; partial results are preserved.

### Professional Desktop Application
- Full main window with menu bar, toolbar, navigation sidebar, content area, and status bar.
- Dashboard with quick actions, system information, and scan statistics (real values only).
- Dark and light themes with a comprehensive design token system.
- Seven navigation views (Dashboard, Scan, Verify, Report, Export, Duplicates, Settings) — only Dashboard and Scan are functional; the rest are professional "coming soon" placeholders.

### Architecture
- Four-layer architecture: Platform → UI → Services → Engine.
- Background-thread scanning with cooperative cancellation.
- Thread-safe event bus for UI marshaling.
- Atomic configuration persistence with corruption recovery.
- Global exception handler with crash reports.
- Structured JSON-line logging with rotating files.

### Packaging
- PyInstaller single-directory bundle for Windows.
- Portable mode (add `portable.marker` beside the executable).
- NSIS installer with shortcuts and Add/Remove Programs registration.
- WiX MSI manifest for enterprise deployment.

## Intentional Limitations

The following features are **not implemented** in Version 1.1.0 by design:

- Export (button present but disabled)
- Verification / manifests
- Reports
- Duplicate detection
- Settings UI (configuration is loaded and persisted but not editable in-app)
- Scan history persistence
- System tray / notifications
- Auto-update / telemetry
- Pause/Resume (buttons present but disabled)

These features will arrive in future versions per the implementation roadmap.

## Known Issues

See [known-issues.md](known-issues.md).
