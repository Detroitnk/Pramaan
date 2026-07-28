# Phase 5 — Wave 3: Runtime Performance & Memory Optimization

## Overview
This wave implements strictly isolated, low-level performance improvements aimed at reducing memory thrashing and eliminating UI freezes during high-frequency events. The focus is entirely on removing unnecessary object allocations and event spam without touching business logic or modifying any core hashing algorithms.

## Domains Targeted
1. **Table Widget Recycling**: Reusing existing `QTableWidgetItem` instances during pagination in the Dashboard to prevent object thrashing and garbage collection spikes.
2. **Progress Event Throttling**: Restricting `EventBus` progress emissions to ~10Hz from background workers to prevent the Qt Event Loop from drowning during high-speed scans of small files.
3. **Formatter Fast-Paths**: Removing expensive `hasattr()` checks and string splits in table formatters that are aggressively invoked by `QSortFilterProxyModel` during searches.

## AI Engineering Directives
*   **Mechanical Execution Only**: Claude is to strictly execute the provided manifests. No independent refactoring is allowed.
*   **Strict Budgets**: Every manifest provides exact edit counts to guarantee tight bounding.
*   **Zero Core Algorithm Changes**: Files in `folderhash/` are out of bounds.

## Manifests
*   `Manifest-2-Table-Recycling.md`
*   `Manifest-3-Progress-Throttling.md`
*   `Manifest-4-Formatter-Fastpaths.md`
