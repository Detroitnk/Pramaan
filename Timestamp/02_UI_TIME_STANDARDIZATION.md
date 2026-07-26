# Phase 2: UI Time Standardization
**CASE A - Architecture Safe** (Frozen Interfaces Not touched)

## Objective
Replace all ad-hoc datetime parsing and formatting in the UI layer with the centralized `time_utils` functions.

## Expected Diff
- **Files**: 3 (`export_view.py`, `verify_view.py`, `export_dialog.py`)
- **LOC**: -15, +9
- **Tests**: 0
- **Risk**: Low
- **Dependencies**: Phase 1 (`time_utils.py`)

## Implementation

### 1. File: `app/ui/views/export_view.py`
- **Function**: `_populate_table()`
- **Action**: Replace inline parsing.
- **Current Lines (371-373)**:
```python
                dt = datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00")).astimezone()
                date_str = dt.strftime("%Y-%m-%d")
                time_str = dt.strftime("%I:%M %p")
```
- **Replace With**:
```python
                from app.utils import time_utils
                date_str = time_utils.format_display_date(entry["timestamp"])
                time_str = time_utils.format_display_time(entry["timestamp"])
```

### 2. File: `app/ui/views/verify_view.py`
- **Function**: `_populate_history()`
- **Action**: Replace inline parsing.
- **Current Lines (398-399)**:
```python
            dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            date_str = dt.strftime("%Y-%m-%d %H:%M:%S")
```
- **Replace With**:
```python
            from app.utils import time_utils
            date_str = time_utils.format_display_datetime(date_str)
```

### 3. File: `app/ui/dialogs/export_dialog.py`
- **Function**: `_populate()`
- **Action**: Replace inline parsing.
- **Current Lines (807-808)**:
```python
                dt = datetime.fromisoformat(session.started_at.replace("Z", "+00:00"))
                scan_time = dt.strftime("%d %b %Y • %I:%M %p")
```
- **Replace With**:
```python
                from app.utils import time_utils
                scan_time = time_utils.format_display_datetime(session.started_at)
```

## Verification
- Export History, Verify History, and Export Dialog **must all display identical formatting** (respecting the Display Policy).
- Verify visually that no inline `datetime.fromisoformat()` parsing remains in these files.

## Rollback
- Revert changes to `export_view.py`, `verify_view.py`, and `export_dialog.py`.

## Definition of Done
- The 3 views use `time_utils` exclusively.
- GUI launches without crashing when rendering these components.
