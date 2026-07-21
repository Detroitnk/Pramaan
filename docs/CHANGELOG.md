# Changelog

All notable changes to this project will be documented in this file.

## [1.1.0-beta] - 2026-07-18

### Architecture Changes
- Implemented **Architecture B+** for Export Dialogs, utilizing an injected `SelectorMode` enum to toggle Standard/Advanced layouts without duplicating orchestration logic.
- Splintered monolithic Engineering Constitution into specialized Markdown documents.

### Major UI Changes
- Replaced static placeholder tiles on the Export View with interactive, debounced, keyboard-accessible selection cards.
- Built the Advanced Export Configuration Grid for Raw Data and Evidence output generation.

### Bug Fixes & Hotfixes
- **HOTFIX-001:** Resolved a P0 `NameError` crash during startup by elevating the `SelectorMode` enum declaration above `__init__` in the class body.
- **HOTFIX-002:** Resolved a P1 runtime `NameError` by explicitly qualifying naked `SelectorMode` references with the `ExportDialog` class namespace.
- **BUG-001 (Phase 1):** Stabilized deferred signal binding in `ExportDialog` to prevent initialization-time attribute access crashes.
