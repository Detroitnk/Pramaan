# PATCH MANIFEST: verification_table.py

### SCOPE EDITS
Function: `VerificationDataTable.__init__()`
ADD (at beginning)
`t = current_theme()`

### PATCH LIST

134
OLD
`layout.setContentsMargins(12, 12, 12, 12)`
NEW
`layout.setContentsMargins(t.spacing.md, t.spacing.md, t.spacing.md, t.spacing.md)`

135
OLD
`layout.setSpacing(8)`
NEW
`layout.setSpacing(t.spacing.sm)`

139
OLD
`filter_layout.setSpacing(8)`
NEW
`filter_layout.setSpacing(t.spacing.sm)`
