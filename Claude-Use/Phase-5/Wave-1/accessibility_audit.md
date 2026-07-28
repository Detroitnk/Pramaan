# Accessibility Audit Report

## 1. Missing Tab Order
* **File:** `app/ui/views/dashboard_view.py`
* **Class:** `DashboardView`
* **Widget:** Interactive cards (e.g., Scan card, Verify card)
* **Function:** `_build_hero_section`, `_build_action_cards`
* **Severity:** High
* **Evidence:** No `setTabOrder` is defined, relying entirely on default layout order, which might skip custom widgets acting as buttons.

* **File:** `app/ui/dialogs/hash_details_dialog.py`
* **Class:** `HashDetailsDialog`
* **Widget:** Copy buttons, close button
* **Function:** `__init__`, `_add_hash_row`
* **Severity:** Medium
* **Evidence:** `setTabOrder` is not explicitly set, potentially breaking logical flow for screen reader users.

## 2. Missing Focus Policy
* **File:** `app/ui/components/stat_card.py`
* **Class:** `StatCard`
* **Widget:** `QFrame`
* **Function:** `__init__`
* **Severity:** High
* **Evidence:** `StatCard` derives from `QFrame` but lacks `setFocusPolicy(Qt.FocusPolicy.StrongFocus)`. Keyboard users cannot tab to these cards if they are intended to be interactive.

* **File:** `app/ui/components/sidebar.py`
* **Class:** `Sidebar`
* **Widget:** Navigation buttons (`QPushButton`)
* **Function:** `_create_nav_button`
* **Severity:** Medium
* **Evidence:** While standard `QPushButton` accepts focus, custom styling might obscure it, and there is no explicit `setFocusPolicy(Qt.FocusPolicy.TabFocus)` to enforce it.

## 3. Missing Accessible Names and Descriptions
* **File:** `app/ui/components/sidebar.py`
* **Class:** `Sidebar`
* **Widget:** Navigation buttons
* **Function:** `_create_nav_button`
* **Severity:** High
* **Evidence:** Only tooltips are set. `setAccessibleName` and `setAccessibleDescription` are completely missing.

* **File:** `app/ui/components/progress_panel.py`
* **Class:** `ProgressPanel`
* **Widget:** Progress bars and status labels
* **Function:** `__init__`
* **Severity:** High
* **Evidence:** No accessible names provided for the progress indicators, making status updates invisible to screen readers.

## 4. Tooltip Inconsistencies
* **File:** `app/ui/views/scan_view.py` / `app/ui/views/verify_view.py`
* **Class:** `ScanView`, `VerifyView`
* **Widget:** Export buttons
* **Function:** `__init__`
* **Severity:** Low
* **Evidence:** Tooltips are set on these specific buttons, but many other interactive icons and buttons across the app lack tooltips completely (e.g., in `dashboard_view.py`).

## 5. Focus Ring Inconsistencies
* **File:** `app/ui/themes/theme_manager.py`
* **Class:** N/A (Stylesheets)
* **Widget:** `QPushButton`, `QLineEdit`
* **Function:** Stylesheet definitions
* **Severity:** Medium
* **Evidence:** Focus rings are defined for some `QPushButton` states (e.g., `QPushButton:focus { border: 2px solid {c.focus_ring}; }`) but may be missing or occluded on custom components like `StatCard` or `QComboBox`.

## 6. High DPI Issues
* **File:** `app/ui/themes/theme_manager.py`, `app/ui/components/stat_card.py`
* **Class:** Multiple
* **Widget:** Layouts and widgets
* **Function:** Various layout methods
* **Severity:** High
* **Evidence:** Extensive use of hardcoded pixel values (e.g., `64 px tall`, `border-radius: 40px;`, `setFixedHeight(100)`). These will not scale proportionally on 150% or 200% scaling, leading to cropped text and misaligned UI elements.

## 7. Color Contrast and High Contrast Issues
* **File:** `app/ui/themes/theme_manager.py`
* **Class:** N/A
* **Widget:** Labels with `role="muted"`
* **Function:** `get_stylesheet`
* **Severity:** Medium
* **Evidence:** `text_muted` relies on hex values that might not pass WCAG AA contrast ratio against `bg_subtle` or `bg_base` in the dark theme. No explicit high-contrast mode palette is detected in the themes module.

## 8. Inaccessible Dialogs
* **File:** `app/ui/dialogs/error_dialog.py`
* **Class:** `ErrorDialog`
* **Widget:** Error message labels
* **Function:** `__init__`
* **Severity:** High
* **Evidence:** Error messages are presented via `QLabel` without `setAccessibleName` or triggering screen reader announcements (e.g., missing ARIA-equivalent roles or explicit focus shifting to the error message).

## 9. Disabled-State Inconsistencies
* **File:** `app/ui/themes/theme_manager.py`
* **Class:** N/A
* **Widget:** `QPushButton:disabled`, `QLineEdit:disabled`
* **Function:** Stylesheet definitions
* **Severity:** Low
* **Evidence:** The visual indication of a disabled state relies solely on opacity or color changes, which may not provide sufficient contrast for visually impaired users.
