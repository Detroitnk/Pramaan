# PATCH MANIFEST: 03_placeholder_view.md

## File
app/ui/views/placeholder_view.py

## Purpose
Migrate PlaceholderView image sizing to semantic tokens.

## Imports
ADD
`from app.ui.themes.theme_manager import current_theme`
Immediately below:
`from app.ui.icons import make_icon`

## Scope Insertions
Function: `PlaceholderView.__init__()`
Insert immediately after:
`super().__init__(parent)`
Code:
`t = current_theme()`

## PATCHES

### Patch 1
FIND
```python
        icon_label.setPixmap(make_icon(icon_name, tone="muted", size=36).pixmap(36, 36))
```
REPLACE WITH
```python
        icon_label.setPixmap(make_icon(icon_name, tone="muted", size=t.sizing.icon_lg).pixmap(t.sizing.icon_lg, t.sizing.icon_lg))
```

## Do Not Touch
KEEP
```python
        layout.setSpacing(0)
```

## Regression Rules
- Only change the specified image dimensions.
- Preserve zero spacing constraints.

## Acceptance Criteria
- Margins successfully migrated to `t.sizing`.

## PATCH COMPLETION RULE
If every FIND pattern was matched:
Implement.
If one FIND pattern is missing:
STOP.
Do not continue.
Report the mismatch.
