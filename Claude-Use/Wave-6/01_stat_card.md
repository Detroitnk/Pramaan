# PATCH MANIFEST: 01_stat_card.md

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
✓ `role="h2"` handling exists in theme
✓ `role="stat"` handling exists in theme
✓ `t.radius.md` exists on theme

If any fail
STOP.
Do not search.
Do not redesign.
Report mismatch.

## File
app/ui/components/stat_card.py

## Purpose
Remove manual typography sizing (trust theme roles) and apply semantic border radius.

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
        self._value_label.setProperty("role", "h2")
        font = self._value_label.font()
        font.setPixelSize(self._preferred_font_size)
        self._value_label.setFont(font)
```
REPLACE WITH
```python
        self._value_label.setProperty("role", "h2")
```

### PATCH 2
FIND
```python
        self._value_label.setProperty("role", "h1")
        font = self._value_label.font()
        font.setPixelSize(22)
        font.setWeight(QFont.Weight.Bold)
        self._value_label.setFont(font)
```
REPLACE WITH
```python
        self._value_label.setProperty("role", "stat")
```

### PATCH 3
FIND
```python
            border.setStyleSheet(
                f"background-color: {color};"
                f" border: none;"
                f" border-bottom-left-radius: 4px;"
                f" border-bottom-right-radius: 4px;"
            )
```
REPLACE WITH
```python
            border.setStyleSheet(
                f"background-color: {color};"
                f" border: none;"
                f" border-bottom-left-radius: {t.radius.md}px;"
                f" border-bottom-right-radius: {t.radius.md}px;"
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
KEEP all logic
KEEP all calculations
KEEP class names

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
