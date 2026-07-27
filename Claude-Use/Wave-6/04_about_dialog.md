# PATCH MANIFEST: 04_about_dialog.md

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
✓ `t.colors.bg_app` token exists
✓ `t.colors.status_warning` token exists

If any fail
STOP.
Do not search.
Do not redesign.
Report mismatch.

## File
app/ui/dialogs/about_dialog.py

## Purpose
Replace hardcoded `#000000` literal in the safe mode badge with `t.colors.bg_app`.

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
        if _diag_runtime.is_safe_mode():
            safe_badge = QLabel("SAFE MODE")
            safe_badge.setProperty("role", "chip")
            safe_badge.setStyleSheet(
                f"QLabel {{ background-color: {t.colors.status_warning}; color: #000000; }}"
            )
```
REPLACE WITH
```python
        if _diag_runtime.is_safe_mode():
            safe_badge = QLabel("SAFE MODE")
            safe_badge.setProperty("role", "chip")
            safe_badge.setStyleSheet(
                f"QLabel {{ background-color: {t.colors.status_warning}; color: {t.colors.bg_app}; }}"
            )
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
KEEP all platform checks
KEEP all about logic
KEEP layout code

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
