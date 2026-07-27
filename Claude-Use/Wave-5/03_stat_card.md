# PATCH MANIFEST: 03_stat_card.md

## File
app/ui/components/stat_card.py

## Purpose
Migrate StatCard text column spacing to semantic tokens.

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
        text_box.setSpacing(1)
```
REPLACE WITH
```python
        text_box.setSpacing(t.spacing.xs)
```

## DO NOT TOUCH
KEEP outer.setContentsMargins(0, 0, 0, 0)
KEEP content_layout.setContentsMargins calculations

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
