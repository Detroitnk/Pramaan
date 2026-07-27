# PATCH MANIFEST: 06_support_page.md

## File
app/ui/views/settings_pages/support_page.py

## Purpose
Migrate SupportPage layout dimensions to semantic tokens.

## Imports
None required (already present).

## Scope Insertions
Function: `SupportPage._add_section()`
Insert immediately after:
`def _add_section(self, main_layout: QVBoxLayout, title: str, description: str, widgets: list[QWidget]) -> QVBoxLayout:`
Code:
`        from app.ui.themes.theme_manager import current_theme`
`        t = current_theme()`

## PATCHES

### Patch 1
FIND
```python
        layout.setContentsMargins(12, 8, 12, 8)
```
REPLACE WITH
```python
        layout.setContentsMargins(t.spacing.md, t.spacing.sm, t.spacing.md, t.spacing.sm)
```

### Patch 2
FIND
```python
        layout.setSpacing(2)
```
REPLACE WITH
```python
        layout.setSpacing(t.spacing.xs)
```

### Patch 3
FIND
```python
        layout.setContentsMargins(8, 2, 8, 2)
```
REPLACE WITH
```python
        layout.setContentsMargins(t.spacing.sm, t.spacing.xs, t.spacing.sm, t.spacing.xs)
```

### Patch 4
FIND
```python
        layout.setSpacing(8)
```
REPLACE WITH
```python
        layout.setSpacing(t.spacing.sm)
```

### Patch 5
FIND
```python
        cards_layout.setSpacing(8)
```
REPLACE WITH
```python
        cards_layout.setSpacing(t.spacing.sm)
```

## Do Not Touch
KEEP
```python
        main.setContentsMargins(0, 0, 16, 0)
```
KEEP
```python
        page_layout.setContentsMargins(0, 0, 0, 0)
```

## Regression Rules
- Only change the `setContentsMargins` and `setSpacing` literals.
- Do not modify structural `main` padding.

## Acceptance Criteria
- Margins successfully migrated to `t.spacing`.

## PATCH COMPLETION RULE
If every FIND pattern was matched:
Implement.
If one FIND pattern is missing:
STOP.
Do not continue.
Report the mismatch.
