# Release Notes

---

# Release Notes — v1.9.0

**Release date:** July 2026
**Desktop version:** 1.9.0
**CLI engine version:** 1.9.0

## Summary

This is the v1.9.0 release of **PRAMAAN** — a professional Windows desktop application for digital forensics, file integrity verification, and cryptographic hash analysis. This release focuses on delivering a complete Premium UI redesign, a centralized semantic design system, and a production-ready user experience while maintaining full compatibility with existing functionality.

---

## 🚀 New Features

* **Premium Dashboard**: Completely redesigned dashboard featuring Hero Statistics, Recent Activity, and modern Quick Actions.
* **Unified Design System**: Introduced centralized semantic tokens for colors, spacing, sizing, typography, elevation, and radius across the entire application.
* **Premium Stat Cards**: New Hero Card variant with refined layouts, improved typography, and modern visual hierarchy.
* **Enhanced Navigation**: Refined Sidebar, Status Bar, and application navigation for improved usability.
* **Modern Empty States**: Redesigned placeholder and empty-state components with theme-aware illustrations and messaging.
* **Professional Dialogs**: Redesigned About, Export, Hash Details, Error, and Completion dialogs with consistent layouts and spacing.
* **Improved Tables**: Enhanced Data Table, Verification Table, Pagination, and Progress Panels for a cleaner and more intuitive experience.
* **Lucide Icon Integration**: Expanded usage of Lucide SVG icons with semantic sizing and theme-aware rendering.

---

## ⚡ Improvements

* **Theme System**: Complete migration to semantic design tokens with centralized theme management.
* **Light & Dark Themes**: Visual consistency and feature parity across both themes.
* **UI Consistency**: Standardized margins, spacing, typography, icon sizes, and component layouts throughout the application.
* **Architecture Cleanup**: Removed legacy UI styling and consolidated presentation logic into reusable components.
* **Export Experience**: Refined Export Center, Export Panels, and report generation workflow.
* **Verification Experience**: Improved Verify Center layouts, filtering, status indicators, and progress presentation.
* **Scan Experience**: Enhanced progress panels, duplicate analysis, and scan workflow presentation.
* **Maintainability**: Reduced UI technical debt by adopting a centralized Single Source of Truth (SSOT) for styling.

---

## 🐞 Bug Fixes

* Fixed multiple UI layout inconsistencies across application views and dialogs.
* Fixed semantic theme token scope issues that could cause runtime `NameError` exceptions.
* Fixed component spacing inconsistencies introduced during design system migration.
* Fixed redundant and shadowed imports across UI modules.
* Fixed packaged application startup issues related to hidden imports in the build pipeline.
* Fixed runtime compatibility issues with PySide6 font weight enumeration.
* Fixed missing imports and minor UI initialization issues discovered during validation.
* Improved overall runtime stability and packaging reliability.

---

## ✅ Validation

* Successfully passed full application compilation.
* Successfully passed runtime initialization testing.
* Successfully passed packaged executable validation.
* Successfully passed regression verification after Phase 4 implementation.
* Successfully validated the official build and release pipeline.

---

## 💻 Developer Notes

Version **1.9.0** completes the **Premium UI Foundation** for PRAMAAN. The application now uses a centralized semantic design system, providing a scalable architecture for future enhancements while significantly improving consistency, maintainability, and user experience.

The next major milestone (**v2.0.0**) will focus on production readiness through accessibility improvements, performance optimization, reliability enhancements, automated testing, and release engineering.


---

## v1.8.0 — Support & Diagnostics Platform

**Release date:** July 2026
**Desktop version:** 1.8.0
**CLI engine version:** 1.7.0

### Summary

PRAMAAN v1.8.0 adds a complete, isolated diagnostics subsystem, CLI flags for safe/diagnostic/headless-test modes, improved update-error classification, export instrumentation, and a full Support & Diagnostics settings page — without touching the scan, hash, or verification engines.

### 🚀 New Features

- **Diagnostics Subsystem** (`app/diagnostics/`): Fully isolated package with system info, dependency, asset, permission, network, and export probes.
- **CLI Flags**: `--safe-mode` (skip update checks, show badge), `--diagnostic` (verbose checkpoint logging), `--self-test` (headless probe runner, exit 0/1/2).
- **Support & Diagnostics Settings Page**: System health dashboard, self test, network diagnostics, export system test, log viewer, repair tools, and diagnostic ZIP generation.
- **Diagnostic ZIP**: One-click `Pramaan_Diagnostic_<date>.zip` with redacted health report, system info, version info, config, filtered env vars, logs, and crash reports.
- **Health Aggregation**: `HealthChecker` orchestrates all probes into a single `HealthReport` with per-section results and overall status rollup.

### ⚡ Improvements

- **Update Error Sub-Classification**: Replaced single "offline" category with 7 sub-kinds (dns_failure, cert_failure, tls_failure, timeout, connection_refused, proxy_error, offline) with user-friendly messages.
- **Export Instrumentation**: Diagnostic checkpoint logging in PDF and DOCX export paths (zero control-flow change).
- **About Dialog**: Shows "SAFE MODE" badge when `--safe-mode` is active.
- **New Dependency**: `psutil>=5.9` for hardware metrics (graceful fallback if unavailable).

### 🐞 Bug Fixes

- Fixed `RateLimitError` being unreachable in `_classify_error` due to subclass ordering (checked after `NetworkError` which matched first).

---

# Release Notes — v1.7.0

**Release date:** July 2026
**Desktop version:** 1.7.0
**CLI engine version:** 1.7.0

## Summary

This is the v1.7.0 release of FolderHash Desktop — a professional Windows desktop application for digital-forensics file integrity.

## 🚀 New Features

- **Folder Hash Scan**: First functional feature to select a folder, pick algorithms, scan, and view results.
- **Completion Hub**: Post-scan summary screen with quick navigation to Export and Verify workflows.
- **Dashboard**: Home screen with quick actions, system info, algorithm display, and scan statistics.
- **14 Hash Algorithms**: Support for SHA-2, SHA-3, BLAKE2, CRC32, Adler32, MD5, and SHA1.
- **Live Progress**: Animated progress bar displaying current file, counters, elapsed time, ETA, and throughput.
- **Results Table**: Searchable, sortable, virtual-model table with color-coded status.
- **Cooperative Cancellation**: Cancel a running scan at any time with partial results preserved.
- **UI Components**: Dark/light themes, Menu bar, Toolbar, Sidebar, and Status bar.
- **Windows Integration**: DPI awareness, AppUserModelID, and taskbar icon.
- **Packaging**: Support for Portable mode, single-directory PyInstaller bundle, NSIS installer, and WiX MSI manifest.

## ⚡ Improvements

- **Configuration**: config.json support with atomic writes, backups, and corruption recovery.
- **Global Exception Handler**: Crash reports are reliably written to disk with a user-friendly dialog.
- **Logging**: Structured logging using rotating JSON-line log files.
- **UX Enhancements**: Support for drag-and-drop folders and extensive keyboard shortcuts (e.g. Ctrl+N, Ctrl+O).

## 🐞 Bug Fixes

- None (Feature Release)

## 📌 Known Issues

See [known-issues.md](known-issues.md).
