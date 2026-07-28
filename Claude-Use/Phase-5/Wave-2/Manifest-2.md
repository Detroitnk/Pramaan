# Manifest 2: Scan & Verify Views (Imports)

## Overview
Resolve verified dead code (unused F401 imports) from `scan_view.py` and `verify_view.py`.

## Target Files
1. `app/ui/views/scan_view.py`
2. `app/ui/views/verify_view.py`

## 1. `app/ui/views/scan_view.py`

### [PRECHECK]
Verify that `PySide6.QtCore` imports `QPropertyAnimation`.
Verify that `PySide6.QtWidgets` imports `QGraphicsOpacityEffect`.
Verify that `folderhash.models` imports `FileStatus`.
Verify that `app.constants` imports `ANIM_COMPLETION_FADE_MS`.

**Crucial Check:** Search for `QPropertyAnimation`, `QGraphicsOpacityEffect`, `FileStatus`, and `ANIM_COMPLETION_FADE_MS` inside the file. 
Occurrences outside the import block = 0. If any runtime reference exists, **STOP** immediately.

### [IMPLEMENTATION]
- **Edit 1:** Remove `QPropertyAnimation` from the `PySide6.QtCore` import block.
- **Edit 2:** Remove `QGraphicsOpacityEffect` from the `PySide6.QtWidgets` import block.
- **Edit 3:** Remove `FileStatus` from the `folderhash.models` import block (or remove the line entirely if it's the only import).
- **Edit 4:** Remove `ANIM_COMPLETION_FADE_MS` from the `app.constants` import block.

## 2. `app/ui/views/verify_view.py`

### [PRECHECK]
Verify that `folderhash.verification.verifier` imports `FileVerifyResult` and `FileVerifyStatus`.
Verify that `app.ui.dialogs.hash_details_dialog` imports `HashDetailsDialog`.
Verify that `app.utils.formatters` imports `format_duration`.

**Crucial Check:** Search for `FileVerifyResult`, `FileVerifyStatus`, `HashDetailsDialog`, and `format_duration`. 
Occurrences outside the import block = 0. If any runtime reference exists, **STOP**.

### [IMPLEMENTATION]
- **Edit 1:** Remove `FileVerifyResult` and `FileVerifyStatus` from the `folderhash.verification.verifier` import block.
- **Edit 2:** Remove `HashDetailsDialog` from the `app.ui.dialogs.hash_details_dialog` import line.
- **Edit 3:** Remove `format_duration` from the `app.utils.formatters` import line.

## [PRECHECK FINAL]
Verify:
- file compiles
- imports unchanged except specified edits
- no wildcard imports
- no duplicate imports
If not, **STOP**.

## [VALIDATION]
- Flake8 run against these two files returns 0 errors.

## Forbidden Changes
- Do not refactor UI layout code.

## Edit Budget
- Maximum edits: 7
If an eighth edit becomes necessary, STOP.

## Diff Budget
- MAX FILES: 2
- MAX INSERTIONS: 5
- MAX DELETIONS: 15

## Regression Rule
- If any tests fail post-edit, revert all changes in this manifest.

## Confidence Rule
- If PRECHECK fails or variables are in use, abort and notify Architect.

## Output Format
- Exact file matches only. 

## STOP
- Proceed to next manifest only on success.
