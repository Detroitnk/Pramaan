# PATCH MANIFEST: pagination.py

### IMPORTS
ADD
`from app.ui.themes.theme_manager import current_theme`
After:
`from app.ui.icons import make_icon`

### SCOPE EDITS
Function: `PaginationPanel.__init__()`
ADD (at beginning)
`t = current_theme()`

### PATCH LIST

59
OLD
`layout.setSpacing(8)`
NEW
`layout.setSpacing(t.spacing.sm)`

64
OLD
`self.prev_btn.setIcon(make_icon("chevron-left", tone="muted", size=14))`
NEW
`self.prev_btn.setIcon(make_icon("chevron-left", tone="muted", size=t.sizing.icon_sm))`

81
OLD
`self.next_btn.setIcon(make_icon("chevron-right", tone="muted", size=14))`
NEW
`self.next_btn.setIcon(make_icon("chevron-right", tone="muted", size=t.sizing.icon_sm))`
