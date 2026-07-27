# PATCH MANIFEST: 01_update_panel.md

## File
app/ui/widgets/update_panel.py

## Purpose
Migrate UpdatePanel layout spacing to semantic tokens.

## Dependency
None

## Imports
Insert immediately after:
```python
    QWidget,
)
```
Insert:
```python
from app.ui.themes.theme_manager import current_theme
```

## Scope Insertions
Insert immediately after:
```python
    def _build_ui(self) -> None:
```
Insert:
```python
        t = current_theme()
```

## PATCHES

### PATCH 1
FIND
```python
        layout.setSpacing(8)
```
REPLACE WITH
```python
        layout.setSpacing(t.spacing.sm)
```

### PATCH 2
FIND
```python
        form.setSpacing(8)
```
REPLACE WITH
```python
        form.setSpacing(t.spacing.sm)
```

## DO NOT TOUCH
KEEP layout.setContentsMargins(0, 0, 0, 0)
KEEP business logic
KEEP network tasks
KEEP threads

## Regression Rules
Only replace listed literals.
No refactoring.
No renaming.
No logic changes.
No API changes.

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

## SUCCESS

SUCCESS means

✓ every FIND matched
✓ every REPLACE completed
✓ compileall passes
✓ main.py launches
✓ no ImportError
✓ no NameError
✓ public API unchanged
✓ visual output unchanged except semantic token usage

STOP.

## PATCH COMPLETION RULE
If every FIND pattern exists exactly once
Proceed.
Otherwise
STOP.
Report mismatch.
