# PATCH MANIFEST: 06_export_view.md

## File
app/ui/views/export_view.py

## Purpose
Migrate ExportView recent exports layout spacing to semantic tokens.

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
            name_layout.setSpacing(2)
```
REPLACE WITH
```python
            name_layout.setSpacing(t.spacing.xs)
```

### PATCH 2
FIND
```python
            dt_layout.setSpacing(2)
```
REPLACE WITH
```python
            dt_layout.setSpacing(t.spacing.xs)
```

## DO NOT TOUCH
KEEP wrapper.setContentsMargins(0, 0, 0, 0)
KEEP all padding structures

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
