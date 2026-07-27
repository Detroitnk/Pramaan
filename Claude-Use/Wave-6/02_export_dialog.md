# PATCH MANIFEST: 02_export_dialog.md

## ABORT RULE

If any PRECHECK fails

OR

any FIND block matches 0 or more than 1 location

OR

a replacement requires modifying code outside this file

STOP immediately.

Do not search.

Do not redesign.

Do not infer.

Report the mismatch only.

## EDIT BUDGET

Maximum modified file:
Current file only

Maximum modified functions:
Listed functions only

Maximum added lines:
15

Maximum deleted lines:
0

Maximum replacements:
Listed patches only

Do not exceed this budget.

## PRECHECK
Verify:
✓ `role="format-option"` exists in theme
✓ `t.sizing.icon_sm` and `t.spacing.inline_gap` are available

If any fail
STOP.
Do not search.
Do not redesign.
Report mismatch.

## File
app/ui/dialogs/export_dialog.py

## Purpose
Replace hardcoded CSS padding and font styles with semantic tokens via f-strings and roles.

## Dependency
None

## Imports
None (already present).

## Scope Insertions
None (already present).

## PATCHES

### PATCH 1
FIND
```python
            self._format_btn.setStyleSheet("text-align: left; padding-left: 10px;")
```
REPLACE WITH
```python
            self._format_btn.setProperty("role", "format-option")
```

### PATCH 2
FIND
```python
            val_lbl = QLabel("-")
            val_lbl.setProperty("role", "bodyStrong")
            if key == "size":
                val_lbl.setStyleSheet("padding-left: 20px; font-weight: 700;")
            else:
                val_lbl.setStyleSheet("padding-left: 20px;")
```
REPLACE WITH
```python
            val_lbl = QLabel("-")
            val_lbl.setProperty("role", "bodyStrong")
            if key == "size":
                val_lbl.setStyleSheet(f"padding-left: {t.sizing.icon_sm + t.spacing.inline_gap}px; font-weight: 700;")
            else:
                val_lbl.setStyleSheet(f"padding-left: {t.sizing.icon_sm + t.spacing.inline_gap}px;")
```

## PATCH IMPACT
Logic:
UNCHANGED

Layout:
UNCHANGED

API:
UNCHANGED

Signals:
UNCHANGED

Theme:
UPDATED

## DO NOT TOUCH
KEEP all dialog signals
KEEP all form structures
KEEP all loops

## Regression Rules
Only replace listed literals.
No refactoring.
No renaming.
No logic changes.
No API changes.

## POSTCHECK
Verify

✓ compileall
✓ main.py
✓ dark mode
✓ light mode
✓ widget opens
✓ no NameError
✓ no AttributeError
✓ no ImportError
✓ no QSS warnings
✓ no layout warnings

## CONFIDENCE RULE

Proceed only if confidence is 100%.

If confidence is less than 100%,

STOP.

Do not guess.

Do not search.

Do not infer missing code.

STOP.

## PATCH COMPLETION RULE
If every FIND pattern exists exactly once
Proceed.
Otherwise
STOP.
Report mismatch.
