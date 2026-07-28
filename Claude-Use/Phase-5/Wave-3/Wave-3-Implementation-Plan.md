# Phase 5 — Wave 3 Implementation Plan

## Objective
Enhance the runtime performance and memory efficiency of the UI layer and background workers without modifying any core business logic, hashing algorithms, or architectural models.

## Pass 1: Table Widget Recycling (Manifest 2)
**Problem**: During pagination in `dashboard_view.py`, `_load_scans_page` and `_load_exports_page` call `setRowCount(0)` followed by `setRowCount(len(entries))`, effectively destroying and recreating thousands of `QTableWidgetItem` objects.
**Solution**: 
1. Remove `setRowCount(0)`.
2. Check if a cell's item already exists via `item = table.item(row, col)`.
3. If the item exists, call `item.setText(val)`. If not, allocate it via `setItem(row, col, QTableWidgetItem(val))`.

## Pass 2: Progress Event Throttling (Manifest 3)
**Problem**: When scanning a folder with 100,000 small files, the workers (`scan_worker.py` and `verification_worker.py`) emit a progress signal to the `EventBus` for *every single file*. This drowns the Qt GUI thread in 100,000 async method dispatches.
**Solution**:
1. Introduce `self._last_progress_emit = 0.0` in the workers' `__init__`.
2. Only invoke `self._emit_progress()` if `(elapsed - self._last_progress_emit) >= 0.1` OR it is the final file (`processed == total`).
3. Update `self._last_progress_emit = elapsed` when emitting.

## Pass 3: Formatter Fast-paths (Manifest 4)
**Problem**: `QSortFilterProxyModel` dynamically queries the model for every cell when the user types in a search box. In `formatters.py`, `format_status_label()` and `format_status_color()` use `hasattr()` and `.split(".")` to defensively handle strings vs Enum objects, causing major string allocation spikes.
**Solution**:
1. Use `isinstance(status, str)` to short-circuit the formatting logic in `format_status_label()` and `format_status_color()`.
2. Prevent `split()` allocation by assuming the caller passes correct types.
