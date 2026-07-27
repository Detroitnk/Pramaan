# PATCH MANIFEST: 02_algorithm_picker.md

## File
app/ui/components/algorithm_picker.py

## Purpose
Migrate AlgorithmPicker layout spacing to semantic tokens.

## Imports
ADD
`from app.ui.themes.theme_manager import current_theme`
Immediately below:
`from app.ui.icons import make_icon`

## Scope Insertions
Function: `AlgorithmPicker.__init__()`
Insert immediately after:
`super().__init__(parent)`
Code:
`t = current_theme()`

## PATCHES

### Patch 1
FIND
```python
        header.setSpacing(8)
```
REPLACE WITH
```python
        header.setSpacing(t.spacing.sm)
```

### Patch 2
FIND
```python
        box.setSpacing(4)
```
REPLACE WITH
```python
        box.setSpacing(t.spacing.xs)
```

## Do Not Touch
KEEP
```python
        outer.setContentsMargins(20, 16, 20, 16)
```
KEEP
```python
        outer.setSpacing(14)
```

## Regression Rules
- Only change the specified `setSpacing` literals.
- Do not modify structural `setContentsMargins`.

## Acceptance Criteria
- Margins successfully migrated to `t.spacing`.

## PATCH COMPLETION RULE
If every FIND pattern was matched:
Implement.
If one FIND pattern is missing:
STOP.
Do not continue.
Report the mismatch.
