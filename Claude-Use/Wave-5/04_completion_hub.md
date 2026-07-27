# PATCH MANIFEST: 04_completion_hub.md

## File
app/ui/views/completion_hub.py

## Purpose
Migrate CompletionHub layout spacing to semantic tokens.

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
        text_col.setSpacing(1)
```
REPLACE WITH
```python
        text_col.setSpacing(t.spacing.xs)
```

### PATCH 2
FIND
```python
        title_text.setSpacing(2)
```
REPLACE WITH
```python
        title_text.setSpacing(t.spacing.xs)
```

### PATCH 3
FIND
```python
        folder_text.setSpacing(2)
```
REPLACE WITH
```python
        folder_text.setSpacing(t.spacing.xs)
```

### PATCH 4
FIND
```python
        warn_text.setSpacing(2)
```
REPLACE WITH
```python
        warn_text.setSpacing(t.spacing.xs)
```

## DO NOT TOUCH
KEEP layout.setContentsMargins calculations
KEEP folder_lay.setContentsMargins calculations
KEEP warn_lay.setContentsMargins calculations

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
