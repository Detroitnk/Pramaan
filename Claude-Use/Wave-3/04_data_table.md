# PATCH MANIFEST: data_table.py

### IMPORTS
ADD
`from app.ui.themes.theme_manager import current_theme`
After:
`from app.ui.icons import make_icon`

### SCOPE EDITS
Function: `_CopyDelegate.__init__()`
ADD (at beginning)
`t = current_theme()`

Function: `DataTable.__init__()`
ADD (at beginning)
`t = current_theme()`

Function: `DataTable._show_context_menu()`
ADD (at beginning)
`t = current_theme()`

### PATCH LIST

220
OLD
`self._icon_pixmap = make_icon("copy", tone="muted", size=14).pixmap(14, 14)`
NEW
`self._icon_pixmap = make_icon("copy", tone="muted", size=t.sizing.icon_sm).pixmap(t.sizing.icon_sm, t.sizing.icon_sm)`

269
OLD
`search_row.setContentsMargins(16, 12, 16, 12)`
NEW
`search_row.setContentsMargins(t.spacing.lg, t.spacing.md, t.spacing.lg, t.spacing.md)`

270
OLD
`search_row.setSpacing(8)`
NEW
`search_row.setSpacing(t.spacing.sm)`

273
OLD
`search_icon.setPixmap(make_icon("search", tone="muted", size=16).pixmap(16, 16))`
NEW
`search_icon.setPixmap(make_icon("search", tone="muted", size=t.sizing.icon_md).pixmap(t.sizing.icon_md, t.sizing.icon_md))`

436
OLD
`copy_hash.setIcon(make_icon("hash", tone="primary", size=16))`
NEW
`copy_hash.setIcon(make_icon("hash", tone="primary", size=t.sizing.icon_md))`

503
OLD
`details.setIcon(make_icon("info", tone="primary", size=16))`
NEW
`details.setIcon(make_icon("info", tone="primary", size=t.sizing.icon_md))`
