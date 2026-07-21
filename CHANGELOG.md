# Changelog

All notable changes to FolderHash Desktop are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
This project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] — 2026-07

### Added

- **Folder Hash Scan** — the first functional feature: select a folder, pick algorithms, scan, view results.
- **Completion Hub** — Post-scan summary screen with quick navigation to Export and Verify workflows.
- **Dashboard** — home screen with quick actions, system info, algorithm display, and scan statistics.
- **14 hash algorithms** — SHA-2 (224/256/384/512), SHA-3 (224/256/384/512), BLAKE2 (b/s), CRC32, Adler32, MD5, SHA1.
- **Live progress** — animated progress bar, current file, file/byte counters, elapsed time, ETA, throughput.
- **Results table** — searchable, sortable, virtual-model table with color-coded status.
- **Cooperative cancellation** — cancel a running scan at any time with partial results preserved.
- **Dark and light themes** — comprehensive design-token system compiled to Qt stylesheets.
- **Menu bar** — File (New Scan, Open Folder, Exit), View (Dashboard, Scan), Tools, Help (Documentation, GitHub, About).
- **Toolbar** — New Scan, Verify*, Report*, Export*, Duplicates*, Settings.
- **Sidebar** — Navigation with Recent Scans and Pinned Folders placeholders.
- **Status bar** — operation status, algorithm, file count, elapsed, version.
- **About dialog** — version, developer, license, engine version, Python, OS.
- **Error dialog** — three-part structure: what, why, what to do.
- **Confirm dialog** — exit confirmation, cancel-scan-and-exit.
- **Global exception handler** — crash reports written to disk, dialog shown if possible.
- **Configuration** — `config.json` with atomic writes, backup, corruption recovery.
- **Drag-and-drop** — drop a folder onto the scan view's folder field.
- **Keyboard shortcuts** — Ctrl+N, Ctrl+O, Ctrl+Q, Alt+1, Alt+2.
- **Structured logging** — rotating JSON-line log files, console output for development.
- **Windows integration** — DPI awareness, AppUserModelID, taskbar icon.
- **Portable mode** — `portable.marker` enables local data storage.
- **PyInstaller packaging** — single-directory bundle with bundled engine, assets, docs.
- **NSIS installer** — shortcuts, uninstaller, Add/Remove Programs registration.
- **WiX MSI manifest** — for enterprise deployment pipelines.
- **Comprehensive test suite** — unit, integration, security, platform, and UI tests.
- **Full documentation** — user guide, developer setup, architecture, build instructions, FAQ, keyboard shortcuts, known issues, release notes.

*\* Placeholder — not functional in this version.*

[1.0.0]: https://github.com/nishantkr18/FolderHash/releases/tag/desktop-v1.0.0
