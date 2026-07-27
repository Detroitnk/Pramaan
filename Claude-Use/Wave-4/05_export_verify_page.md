# PATCH MANIFEST: 05_export_verify_page.md

## File
app/ui/views/settings_pages/export_verify_page.py

## Purpose
Migrate ExportVerifyPage layout spacing to semantic tokens.

## Imports
ADD
`from app.ui.themes.theme_manager import current_theme`
Immediately below:
`from app.ui.views.settings_view import BaseSettingsPage`

## Scope Insertions
Function: `ExportVerifyPage._build_ui()`
Insert immediately after:
`def _build_ui(self) -> None:`
Code:
`        t = current_theme()`

## PATCHES

### Patch 1
FIND
```python
        main_layout.setSpacing(24)
```
REPLACE WITH
```python
        main_layout.setSpacing(t.spacing.section_spacing)
```

## Do Not Touch
KEEP
```python
        main_layout.setContentsMargins(0, 0, 16, 0)
```
KEEP
```python
        outer_layout.setContentsMargins(0, 0, 0, 0)
```

## Regression Rules
- Only change the specified `setSpacing` literals.
- Do not modify structural `setContentsMargins` padding.

## Acceptance Criteria
- Margins successfully migrated to `t.spacing`.

## PATCH COMPLETION RULE
If every FIND pattern was matched:
Implement.
If one FIND pattern is missing:
STOP.
Do not continue.
Report the mismatch.
