# Phase 3: Filename Standardization
**CASE A - Architecture Safe** (Frozen Interfaces Not touched)

## Objective
Ensure generated export filenames are deterministic.
**Decision**: The filename should represent the **Export Timestamp** (when the export was created), not the Scan timestamp. This ensures multiple subsequent exports (like filtered exports of the same scan) have unique, identifiable filenames.

## Expected Diff
- **Files**: 1 (`app/services/export_service.py`)
- **LOC**: -4, +3
- **Tests**: 0
- **Risk**: Low
- **Dependencies**: Phase 1 (`time_utils.py`)

## Implementation

### 1. File: `app/services/export_service.py`
- **Function**: `generate_filename()`
- **Action**: Replace `datetime.now()` logic with `time_utils.format_filename()` based on the exact moment of export generation.
- **Current Lines (953-956)**:
```python
    now = datetime.now()
    date = now.strftime("%Y-%m-%d")
    time = now.strftime("%H%M%S")
    timestamp = f"{date}_{time}"
```
- **Replace With**:
```python
    from app.utils import time_utils
    # Filename represents the unique point in time this export was created
    timestamp = time_utils.format_filename(time_utils.now_utc())
```

## Verification
- Trigger an export from the UI.
- Verify the generated filename respects the new standardized UTC format without timezone symbols (e.g., `_2026-07-20_143000_`).

## Rollback
- Revert changes to `export_service.py`.

## Definition of Done
- Filenames no longer use localized system times and exclusively use the unified formatting utility.
