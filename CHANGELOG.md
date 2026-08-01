# Changelog

All notable changes to FolderHash Desktop are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
This project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

# PRAMAAN v1.10.5

**Release Date:** August 1, 2026

## 🎉 Highlights

This maintenance release focuses on stability, reliability, documentation synchronization, and finalizing the Export Engine V2 migration.

---

## ✨ What's New

### ✅ Export Engine Migration Complete

The legacy export implementation has been fully replaced by the new Export Engine V2.

Supported formats:

* PDF
* DOCX
* CSV
* JSON
* TXT
* HTML
* Manifest

---

## 🚀 Improvements

### Export System

* Finalized renderer architecture.
* Improved pipeline dispatch.
* Better modularity.
* Cleaner contracts.
* Enhanced maintainability.

### Documentation

* Updated project documentation.
* Architecture synchronization.
* Export pipeline documentation refresh.
* Release repository documentation synchronization.

---

## 🐛 Bug Fixes

* Fixed remaining runtime import issues.
* Restored shared filename generation utility.
* Corrected Export Dialog imports.
* Fixed V2 export integration.
* Removed remaining legacy runtime dependencies.
* Improved module loading reliability.

---

## 🔒 Stability

* Complete runtime validation.
* Full regression verification.
* Import verification.
* Documentation consistency checks.
* Architecture audit completed.

---

## 🧪 Quality Assurance

* ~400 automated tests executed successfully.
* Regression suite passed.
* Golden fixture validation.
* Import verification.
* Runtime validation.
* Architecture audit completed.

---

## 📦 Internal Improvements

* Repository cleanup.
* Dead code removal.
* Documentation modernization.
* Final migration cleanup.
* Code quality improvements.

---

## 📚 Developer Improvements

* Updated architecture documentation.
* Improved ADRs.
* Cleaner project structure.
* Better separation of concerns.

---

## Upgrade Recommendation

**Highly recommended** for all PRAMAAN Desktop users.

This release provides improved stability, a cleaner architecture, and completes the migration to the new Export Engine.

---

### Looking Ahead

Future releases will focus on:

* Additional export capabilities
* Performance optimizations
* UI enhancements
* New forensic features
* Continued stability improvements

---

# PRAMAAN v1.10.0

**Release Date:** July 31, 2026

## 🎉 Highlights

This release represents the largest architectural improvement in PRAMAAN's history, introducing a completely redesigned export engine, stronger separation of concerns, improved maintainability, and official PRAMAAN branding.

---

## ✨ Major Features

### 🏗️ Export Engine V2

* Complete export subsystem redesign.
* New modular renderer architecture.
* Pipeline-based export engine.
* Central renderer registry.
* Immutable `ReportData` model.
* Document and Data pipeline separation.
* Improved scalability for future formats.

### 📄 Supported Export Formats

All export formats are now powered by the new architecture:

* PDF
* DOCX
* CSV
* JSON
* TXT
* HTML
* Manifest

---

## 🚀 Improvements

### Performance

* Eliminated unnecessary layout generation for data exports.
* Reduced processing overhead.
* Better scalability for large exports.

### Architecture

* PipelineType dispatch.
* ExportFacade orchestration.
* Modular renderer implementation.
* Cleaner contracts.
* Improved maintainability.

### Documentation

* New Architecture Decision Records (ADRs).
* Updated architecture documentation.
* Export pipeline documentation.
* Developer documentation improvements.

---

## 🛠️ Branding

* PRAMAAN branding rollout.
* Desktop branding isolation.
* Repository restructuring.
* Versioning improvements.

---

## 🐛 Bug Fixes

* Export engine stability improvements.
* Improved JSON serialization.
* CSV compatibility improvements.
* Better Unicode handling.
* Improved HTML escaping.
* TXT formatting parity.
* Better renderer isolation.

---

## 🔒 Reliability

* Extensive regression testing.
* Golden fixture testing.
* Improved architecture validation.
* Cleaner dependency boundaries.

---

## 📦 Internal

* Legacy ExportService removed.
* Renderer Registry introduced.
* ReportData mapper improvements.
* Documentation synchronization.

---

**Recommended for:** All users.

---

# PRAMAAN v1.9.0

**Release Date:** July 28, 2026

## 🎉 Highlights

A major user interface modernization introducing the Premium UI, new design system, and significant runtime improvements.

---

## ✨ New Features

### 🎨 Premium UI

* Complete Premium UI redesign.
* Modern visual appearance.
* Improved navigation.
* Better usability.

### 🧩 Design System

* Unified design language.
* Standardized UI components.
* Improved visual consistency.
* Better theming foundation.

---

## 🚀 Improvements

### Export Center

* Fixed Export Center layout oscillation.
* Improved layout stability.
* Better responsiveness.

### Runtime

* Multiple runtime stability improvements.
* Improved rendering performance.
* Better UI responsiveness.

---

## 🐛 Bug Fixes

* Fixed Export Center layout freeze.
* Fixed runtime UI inconsistencies.
* Removed obsolete components.
* General stability improvements.

---

## 🧹 Maintenance

* Removed unused `report_view.py`.
* UI refactoring.
* Internal cleanup.

---

**Recommended for:** All users.

---

# PRAMAAN v1.8.0

**Release Date:** July 23, 2026

## 🎉 Highlights

This release introduces the first major maintenance and diagnostics update for PRAMAAN, laying the foundation for easier troubleshooting, improved reliability, and future automatic updates.

---

## ✨ New Features

### 🛠️ Support & Diagnostics

* Added comprehensive diagnostic capabilities.
* Improved error reporting.
* Enhanced troubleshooting workflow.
* Better runtime logging.

### ⚙️ System Health Improvements

* Improved application stability.
* Better detection of runtime issues.
* Enhanced support tooling.

---

## 🚀 Improvements

* Improved overall application reliability.
* Better internal architecture.
* Optimized startup process.
* Reduced maintenance complexity.

---

## 🐛 Bug Fixes

* Fixed multiple stability issues.
* Improved exception handling.
* Better recovery from unexpected failures.

---

## 📦 Internal Changes

* Refactored internal diagnostic services.
* Improved logging architecture.
* Code cleanup and maintenance.

---

**Recommended for:** All users.

---


## [1.1.0] — 2026-07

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

[1.1.0]: https://github.com/nishantkr18/FolderHash/releases/tag/desktop-v1.1.0
