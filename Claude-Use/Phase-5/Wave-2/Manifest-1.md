# Manifest 1: Dashboard & Export Views (Imports)

## Overview
Resolve verified dead code (unused F401 imports) from `export_view.py`.

## Target Files
1. `app/ui/views/export_view.py`

## ALREADY IMPLEMENTED RULE
If a requested behavior already exists, replace that edit with "Already implemented". Do not modify code.

## 1. `app/ui/views/export_view.py`

### [PRECHECK]
Verify that `PySide6.QtGui` imports `QFontMetrics`.

**Crucial Check:** Search for `QFontMetrics`. Occurrences outside the import block = 0. If any runtime reference exists, **STOP**.

### [IMPLEMENTATION]
- **Edit 1:** Remove `QFontMetrics` from the `PySide6.QtGui` import block.

## [PRECHECK FINAL]
Verify:
- file compiles
- imports unchanged except specified edits
- no wildcard imports
- no duplicate imports
If not, **STOP**.

## [VALIDATION]
- Flake8 run against this file returns 0 errors.

## Forbidden Changes
- Do not refactor UI layout code.
- Do not add new imports.

## Edit Budget
- Maximum edits: 1
If a second edit becomes necessary, STOP.

## Diff Budget
- MAX FILES: 1
- MAX INSERTIONS: 0
- MAX DELETIONS: 5

## Regression Rule
- If any tests fail post-edit, revert all changes in this manifest.

## Confidence Rule
- If PRECHECK fails or variables are in use, abort and notify Architect.

## Output Format
- Exact file matches only. 

## STOP
- Proceed to next manifest only on success.
