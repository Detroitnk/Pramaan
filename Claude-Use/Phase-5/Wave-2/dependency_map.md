# Dependency Map: Wave 2 (UI Views Hardening)

This map tracks the public API and dependency risks associated with removing unused imports from the target UI view files. Because we are only removing unused imports and unused local variables, the structural risk is exceptionally low.

## 1. `app/ui/views/dashboard_view.py`
* **Target Removals:** `platform`, `QFont`, `QFontMetrics`, `QSizePolicy`, `DESKTOP_VERSION`, `ENGINE_VERSION`.
* **Local Variables:** `folder_name` (line 273).
* **Dependencies:** Relies on theme manager and custom components. None of the removed imports are used downstream.
* **Public API Risk:** None.
* **Qt Parents:** N/A for imports.

## 2. `app/ui/views/scan_view.py`
* **Target Removals:** `QPropertyAnimation`, `QGraphicsOpacityEffect`, `FileStatus`, `ANIM_COMPLETION_FADE_MS`.
* **Dependencies:** Used for directory scanning UI. Previous animations were likely refactored into the central theme/effects engine, leaving these imports stale.
* **Public API Risk:** None.

## 3. `app/ui/views/verify_view.py`
* **Target Removals:** `FileVerifyResult`, `FileVerifyStatus`, `HashDetailsDialog`, `format_duration`.
* **Local Variables:** `exc` (lines 323, 326).
* **Dependencies:** Used for the verification UI.
* **Public API Risk:** None. The removed imports are models and dialogs that were likely used in earlier prototype iterations of this view.

## 4. `app/ui/views/settings_view.py`
* **Target Removals:** `Callable`, `Any`, `Qt`, `QSpacerItem`, `QSizePolicy`.
* **Dependencies:** Coordinates the settings pages.
* **Public API Risk:** None. Standard cleanup.

## 5. `app/ui/views/settings_pages/*.py`
* **Target Removals:** `Qt` (multiple files), `Path`, `QSizePolicy`.
* **Dependencies:** Individual settings panels.
* **Public API Risk:** None.

## 6. `app/ui/views/export_view.py`
* **Target Removals:** `QFontMetrics`.
* **Public API Risk:** None.
