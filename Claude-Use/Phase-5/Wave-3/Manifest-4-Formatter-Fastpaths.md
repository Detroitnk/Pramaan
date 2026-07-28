# Manifest 4 — Formatter Fast-Paths

## PRECHECK FINAL
1. Inspect `app/utils/formatters.py`.
2. Find `format_status_label(status: FileStatus | str)`.
3. Verify it contains `hasattr(status, "name")` or `.split(".")[-1]`.

If ANY condition is false, STOP.

## IMPLEMENTATION

### File: `app/utils/formatters.py`

**Step 1:** Optimize `format_status_label`.
Replace:
```python
def format_status_label(status: FileStatus | str) -> str:
    """Convert a file status to a human-readable label.
    
    Args:
        status: A FileStatus enum or its string value (e.g., "HASHED", "SKIPPED", "ERROR")
    
    Returns:
        Display label (e.g., "Hashed", "Skipped", "Error")
    """
    # Handle both FileStatus enum and string values
    status_str = status.name if hasattr(status, "name") else str(status).split(".")[-1]
    label, _ = _STATUS_LABELS.get(status_str, (str(status), "neutral"))
    return label
```
With:
```python
def format_status_label(status: FileStatus | str) -> str:
    """Convert a file status to a human-readable label.
    
    Args:
        status: A FileStatus enum or its string value (e.g., "HASHED", "SKIPPED", "ERROR")
    
    Returns:
        Display label (e.g., "Hashed", "Skipped", "Error")
    """
    # Fast path for strings vs Enum. Bypasses expensive hasattr/split overhead 
    # when heavily invoked by QSortFilterProxyModel.
    if isinstance(status, str):
        status_str = status.split(".")[-1] if "." in status else status
    else:
        status_str = status.name
        
    label, _ = _STATUS_LABELS.get(status_str, (str(status), "neutral"))
    return label
```

**Step 2:** Optimize `format_status_color`.
Replace:
```python
def format_status_color(status: FileStatus | str) -> QColor:
    """Get the semantic color for a file status.
    
    Args:
        status: A FileStatus enum or its string value
    
    Returns:
        QColor for the status role (success=green, error=red, neutral=gray)
    """
    # Handle both FileStatus enum and string values
    status_str = status.name if hasattr(status, "name") else str(status).split(".")[-1]
    _, color_role = _STATUS_LABELS.get(status_str, ("", "neutral"))
    return _STATUS_COLORS.get(color_role, _STATUS_COLORS["neutral"])
```
With:
```python
def format_status_color(status: FileStatus | str) -> QColor:
    """Get the semantic color for a file status.
    
    Args:
        status: A FileStatus enum or its string value
    
    Returns:
        QColor for the status role (success=green, error=red, neutral=gray)
    """
    # Fast path for strings vs Enum. Bypasses expensive hasattr/split overhead 
    # when heavily invoked by QSortFilterProxyModel.
    if isinstance(status, str):
        status_str = status.split(".")[-1] if "." in status else status
    else:
        status_str = status.name
        
    _, color_role = _STATUS_LABELS.get(status_str, ("", "neutral"))
    return _STATUS_COLORS.get(color_role, _STATUS_COLORS["neutral"])
```

## VALIDATION
1. Run `python -m compileall app`.
2. Start the application. Open a scan results table. 
3. Type text rapidly into the search filter box. The UI should remain highly responsive without freezing.

## EDIT BUDGET
* `app/utils/formatters.py`: 2 chunks.
