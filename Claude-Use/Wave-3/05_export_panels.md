# PATCH MANIFEST: export_panels.py

### IMPORTS
ADD
`from app.ui.themes.theme_manager import current_theme`
After:
`from folderhash.models import HashResult`

### SCOPE EDITS
Function: `EntireScanPanel.__init__()`
ADD (at beginning)
`t = current_theme()`

Function: `DuplicateAnalysisPanel.__init__()`
ADD (at beginning)
`t = current_theme()`

Function: `SelectedFilesPanel._build_ui()`
ADD (at beginning)
`t = current_theme()`

Function: `FilterPanel._build_ui()`
ADD (at beginning)
`t = current_theme()`

Function: `DuplicateGroupPanel._build_ui()`
ADD (at beginning)
`t = current_theme()`

### PATCH LIST

289
OLD
`layout.setSpacing(8)`
NEW
`layout.setSpacing(t.spacing.sm)`

312
OLD
`layout.setSpacing(8)`
NEW
`layout.setSpacing(t.spacing.sm)`

359
OLD
`layout.setSpacing(8)`
NEW
`layout.setSpacing(t.spacing.sm)`

430
OLD
`layout.setSpacing(8)`
NEW
`layout.setSpacing(t.spacing.sm)`

480
OLD
`layout.setSpacing(12)`
NEW
`layout.setSpacing(t.spacing.md)`
