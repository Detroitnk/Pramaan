# PATCH MANIFEST: 03_support_page.md

## ABORT RULE

If any PRECHECK fails

OR

any FIND block matches 0 or more than 1 location

OR

a replacement requires modifying code outside this file

STOP immediately.

Do not search.

Do not redesign.

Do not infer.

Report the mismatch only.

## EDIT BUDGET

Maximum modified file:
Current file only

Maximum modified functions:
Listed functions only

Maximum added lines:
15

Maximum deleted lines:
0

Maximum replacements:
Listed patches only

Do not exceed this budget.

## PRECHECK
Verify:
✓ Global QSS supports `QLabel[status="success"]`
✓ Global QSS supports `QLabel[status="warning"]`
✓ Global QSS supports `QLabel[status="error"]`
✓ Global QSS supports `QLabel[status="neutral"]`
✓ Stylesheet engine updates on dynamic property changes

If any fail
STOP.
Do not search.
Do not redesign.
Report mismatch.

## File
app/ui/views/settings_pages/support_page.py

## Purpose
Replace hardcoded color mapping dictionaries with native `theme_manager` status roles, and semantic margins.

## Dependency
None

## Imports
None (already present).

## Scope Insertions
None (already present).

## PATCHES

### PATCH 1
FIND
```python
class _StatusCard(QWidget):
    """Small card showing a label and status indicator."""

    _COLORS = {
        "pass": "#16a34a",
        "warn": "#ea580c",
        "fail": "#dc2626",
        "pending": "#6b7280",
    }
```
REPLACE WITH
```python
class _StatusCard(QWidget):
    """Small card showing a label and status indicator."""
```

### PATCH 2
FIND
```python
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(2)
```
REPLACE WITH
```python
        layout = QVBoxLayout(self)
        layout.setContentsMargins(t.spacing.md, t.spacing.sm, t.spacing.md, t.spacing.sm)
        layout.setSpacing(t.spacing.xs)
```

### PATCH 3
FIND
```python
    def set_status(self, text: str, status: str = "pass") -> None:
        color = self._COLORS.get(status, self._COLORS["pending"])
        self._value.setText(text)
        self._value.setStyleSheet(f"color: {color};")
```
REPLACE WITH
```python
    def set_status(self, text: str, status: str = "pass") -> None:
        status_map = {"pass": "success", "warn": "warning", "fail": "error", "pending": "neutral"}
        self._value.setText(text)
        self._value.setProperty("status", status_map.get(status, "neutral"))
        self._value.style().unpolish(self._value)
        self._value.style().polish(self._value)
```

### PATCH 4
FIND
```python
class _ResultRow(QWidget):
    """Single row showing a check result."""

    _ICONS = {"pass": "[PASS]", "warn": "[WARN]", "fail": "[FAIL]"}
    _COLORS = {"pass": "#16a34a", "warn": "#ea580c", "fail": "#dc2626"}
```
REPLACE WITH
```python
class _ResultRow(QWidget):
    """Single row showing a check result."""

    _ICONS = {"pass": "[PASS]", "warn": "[WARN]", "fail": "[FAIL]"}
```

### PATCH 5
FIND
```python
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 2, 8, 2)
        layout.setSpacing(8)
```
REPLACE WITH
```python
        layout = QHBoxLayout(self)
        layout.setContentsMargins(t.spacing.sm, 2, t.spacing.sm, 2)
        layout.setSpacing(t.spacing.sm)
```

### PATCH 6
FIND
```python
        icon = self._ICONS.get(status, "[?]")
        color = self._COLORS.get(status, "#6b7280")

        status_label = QLabel(icon)
        status_label.setStyleSheet(f"color: {color};")
        status_label.setProperty("role", "bodyStrong")
```
REPLACE WITH
```python
        status_map = {"pass": "success", "warn": "warning", "fail": "error"}
        icon = self._ICONS.get(status, "[?]")

        status_label = QLabel(icon)
        status_label.setProperty("status", status_map.get(status, "neutral"))
```

## PATCH IMPACT
Logic:
UNCHANGED

Layout:
UNCHANGED

API:
UNCHANGED

Signals:
UNCHANGED

Theme:
UPDATED

## DO NOT TOUCH
KEEP all other logic
KEEP dictionary usages that are not modified

## Regression Rules
Only replace listed literals.
No refactoring.
No renaming.
No logic changes.
No API changes.

## POSTCHECK
Verify

✓ compileall
✓ main.py
✓ dark mode
✓ light mode
✓ widget opens
✓ no NameError
✓ no AttributeError
✓ no ImportError
✓ no QSS warnings
✓ no layout warnings

## CONFIDENCE RULE

Proceed only if confidence is 100%.

If confidence is less than 100%,

STOP.

Do not guess.

Do not search.

Do not infer missing code.

STOP.

## PATCH COMPLETION RULE
If every FIND pattern exists exactly once
Proceed.
Otherwise
STOP.
Report mismatch.
