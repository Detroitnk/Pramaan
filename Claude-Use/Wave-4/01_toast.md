# PATCH MANIFEST: 01_toast.md

## File
app/ui/components/toast.py

## Purpose
Migrate Toast component layout dimensions to semantic tokens.

## Imports
None required (already present).

## Scope Insertions
None required (already present).

## PATCHES

### Patch 1
FIND
```python
        layout.setContentsMargins(14, 10, 18, 10)
```
REPLACE WITH
```python
        layout.setContentsMargins(t.spacing.md, t.spacing.sm, t.spacing.lg, t.spacing.sm)
```

## Do Not Touch
- Any spacing logic related to positioning toasts globally (`_reposition`).
- Explicit icon sizing.

## Regression Rules
- Only change the `setContentsMargins` literal values.
- Do not modify animations or layout logic.

## Acceptance Criteria
- Margins successfully migrated to `t.spacing`.

## PATCH COMPLETION RULE
If every FIND pattern was matched:
Implement.
If one FIND pattern is missing:
STOP.
Do not continue.
Report the mismatch.
