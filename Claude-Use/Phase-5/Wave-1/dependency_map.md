# Dependency Map for Wave 1 Modification

This document details every file that will require modifications for Phase 5 Wave 1, analyzing their dependencies, relationships, and potential risks when applying accessibility and DPI updates.

## 1. `app/ui/views/dashboard_view.py`
* **Imports:** `PySide6.QtWidgets`, `PySide6.QtCore`, `app.ui.components.stat_card`
* **Dependencies:** Relies on `StatCard` and global theme settings for layout sizes.
* **Signals:** None directly altered by accessibility changes.
* **Slots:** None directly altered by accessibility changes.
* **Public API Risks:** Low. Modifying tab order and focus policies does not change the public signature.
* **Qt Parent Relationships:** Cards are children of layout containers within `DashboardView`. Tab order must be set sequentially through these siblings.

## 2. `app/ui/components/stat_card.py`
* **Imports:** `PySide6.QtWidgets`, `PySide6.QtCore`, `PySide6.QtGui`
* **Dependencies:** `make_pixmap`, `current_theme`.
* **Signals:** N/A
* **Slots:** N/A
* **Public API Risks:** Low. Adding `setFocusPolicy` and `keyPressEvent` overrides (to simulate clicks) won't alter the constructor but changes behavior.
* **Qt Parent Relationships:** Inherits from `QFrame`. Acts as a parent to internal labels and icons. Needs focus policy adjusted at the `QFrame` level.

## 3. `app/ui/components/sidebar.py`
* **Imports:** `PySide6.QtWidgets`, `PySide6.QtCore`
* **Dependencies:** Depends on theme manager for icon rendering and spacing.
* **Signals:** `nav_requested(str)`
* **Slots:** `_on_nav_clicked`
* **Public API Risks:** Medium. Changing button roles or adding accessible descriptions might conflict with existing tooltip logic.
* **Qt Parent Relationships:** Contains `QPushButton` elements mapped to a layout. `setAccessibleName` and `setAccessibleDescription` must be applied to these children.

## 4. `app/ui/components/progress_panel.py`
* **Imports:** `PySide6.QtWidgets`, `PySide6.QtCore`
* **Dependencies:** Theme sizing for progress bar width/height.
* **Signals:** `canceled`
* **Slots:** `update_progress`
* **Public API Risks:** Low. Screen reader announcements might require overriding value changed events.
* **Qt Parent Relationships:** Contains `QProgressBar` and `QLabel`. Needs accessible names assigned to the progress bar to communicate status automatically.

## 5. `app/ui/views/scan_view.py` and `app/ui/views/verify_view.py`
* **Imports:** Core UI components and layouts.
* **Dependencies:** File browser, algorithm picker.
* **Signals:** Action signals for scanning/verifying.
* **Slots:** Handlers for UI state changes.
* **Public API Risks:** Low. Adding consistent tooltips and explicit tab orders.
* **Qt Parent Relationships:** Parent to multiple complex widgets. Tab order must route logically from source selection -> algorithm -> start button.

## 6. `app/ui/themes/theme_manager.py`
* **Imports:** None directly UI-bound, pure Python logic for CSS string generation.
* **Dependencies:** `themes.base`, `themes.dark`, `themes.light`.
* **Signals:** N/A
* **Slots:** N/A
* **Public API Risks:** High. Modifying `px` to `em` or scalable units (using DPI logic) could break Phase 4 premium styling across the entire app.
* **Qt Parent Relationships:** N/A. Feeds stylesheets to `QApplication`.

## 7. `app/ui/dialogs/error_dialog.py`, `export_dialog.py`, `hash_details_dialog.py`
* **Imports:** Dialog base classes.
* **Dependencies:** Parent window for modality.
* **Signals:** Acceptance/Rejection signals.
* **Slots:** Button handlers.
* **Public API Risks:** Medium. Forcing focus to specific error labels upon open changes the default Qt focus behavior.
* **Qt Parent Relationships:** `QDialog` acts as the root. Content widgets need explicit tab ordering leading to the Ok/Cancel buttons.

## 8. `app/ui/main_window.py`
* **Imports:** All major views and dialogs.
* **Dependencies:** Overall application state.
* **Signals:** Global state broadcasts.
* **Slots:** View switching.
* **Public API Risks:** Low.
* **Qt Parent Relationships:** Root window. Needs a global tab order policy if navigating between sidebar and main content areas.
