# PATCH MANIFEST: progress_panel.py

### IMPORTS
ADD
`from app.ui.themes.theme_manager import current_theme`
After:
`from app.utils.formatters import (`

### SCOPE EDITS
Function: `_stat_chip()`
ADD (at beginning)
`t = current_theme()`

### PATCH LIST

74
OLD
`self._cancel_btn.setIconSize(QSize(14, 14))`
NEW
`self._cancel_btn.setIconSize(QSize(t.sizing.icon_sm, t.sizing.icon_sm))`

95
OLD
`metrics_row.setSpacing(20)`
NEW
`metrics_row.setSpacing(t.spacing.section_spacing)`

119
OLD
`chip_layout.setSpacing(4)`
NEW
`chip_layout.setSpacing(t.spacing.xs)`
