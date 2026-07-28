# Manifest 3: Settings Views & Sub-pages (Imports)

## Overview
Resolve verified dead code (unused F401 imports) from `settings_view.py` and all `settings_pages/*.py`.

## Target Files
1. `app/ui/views/settings_view.py`
2. `app/ui/views/settings_pages/general_page.py`
3. `app/ui/views/settings_pages/export_verify_page.py`
4. `app/ui/views/settings_pages/performance_page.py`
5. `app/ui/views/settings_pages/scan_page.py`
6. `app/ui/views/settings_pages/support_page.py`

## 1. `app/ui/views/settings_view.py`

### [PRECHECK]
Verify that `typing` imports `Callable` and `Any`.
Verify that `PySide6.QtCore` imports `Qt`.
Verify that `PySide6.QtWidgets` imports `QSpacerItem` and `QSizePolicy`.

**Crucial Check:** Search for `Callable`, `Any`, `Qt`, `QSpacerItem`, and `QSizePolicy`. 
Occurrences outside the import block = 0. If any runtime reference exists, **STOP** immediately.

### [IMPLEMENTATION]
- **Edit 1:** Remove `Callable` and `Any` from the `typing` import block.
- **Edit 2:** Remove `Qt` from the `PySide6.QtCore` import block.
- **Edit 3:** Remove `QSpacerItem` and `QSizePolicy` from the `PySide6.QtWidgets` import block.

## 2. Settings Pages (Files 2-6)

### [PRECHECK]
Verify `PySide6.QtCore` imports `Qt` in `general_page.py`, `export_verify_page.py`, `performance_page.py`, `scan_page.py`.
Verify `pathlib` imports `Path` in `support_page.py`.
Verify `PySide6.QtWidgets` imports `QSizePolicy` in `support_page.py`.

**Crucial Check:** Search for `Qt` in the respective files, `Path` in `support_page.py`, and `QSizePolicy` in `support_page.py`. 
Occurrences outside the import block = 0. If any runtime reference exists, **STOP**.

### [IMPLEMENTATION]
- **Edit 1:** Remove `Qt` from `PySide6.QtCore` imports in `general_page.py`, `export_verify_page.py`, `performance_page.py`, and `scan_page.py`.
- **Edit 2:** Remove `Path` from `pathlib` in `support_page.py`.
- **Edit 3:** Remove `QSizePolicy` from `PySide6.QtWidgets` in `support_page.py`.

## [PRECHECK FINAL]
Verify:
- file compiles
- imports unchanged except specified edits
- no wildcard imports
- no duplicate imports
If not, **STOP**.

## [VALIDATION]
- Flake8 run against these files returns 0 errors.

## Forbidden Changes
- Do not alter UI elements.
- Do not modify save/load logic.

## Edit Budget
- Maximum edits: 6
If a seventh edit becomes necessary, STOP.

## Diff Budget
- MAX FILES: 6
- MAX INSERTIONS: 0
- MAX DELETIONS: 25

## Regression Rule
- If any tests fail post-edit, revert all changes in this manifest.

## Confidence Rule
- If PRECHECK fails or variables are in use, abort and notify Architect.

## Output Format
- Exact file matches only. 

## STOP
- Proceed to next manifest only on success.
