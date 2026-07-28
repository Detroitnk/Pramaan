# Implementation Plan: Phase 5 Wave 1

This roadmap details the sequential implementation steps for achieving Accessibility & UX Polish. Claude must strictly adhere to these passes.

## Pass 1: Keyboard Navigation
*   **Objective:** Ensure all interactive elements can receive keyboard focus and be activated via the keyboard (Space/Enter).
*   **Target Components:**
    *   `StatCard` (`app/ui/components/stat_card.py`): Inherit from `QFrame` but act as a button. Must handle `keyPressEvent`.
    *   Dashboard interactive cards.
    *   Custom widgets acting as toggles or buttons.
*   **Actions:**
    *   Apply `Qt.FocusPolicy.StrongFocus` or `TabFocus` to all custom interactive widgets.
    *   Implement `keyPressEvent` overrides to trigger clicked signals on `Qt.Key_Space` and `Qt.Key_Return`.

## Pass 2: Focus Management (Tab Order)
*   **Objective:** Define a logical, linear path for keyboard users through every view and dialog.
*   **Target Components:**
    *   All views (`scan_view.py`, `verify_view.py`, `dashboard_view.py`, etc.).
    *   All dialogs (`error_dialog.py`, `hash_details_dialog.py`, etc.).
    *   `MainWindow` cross-component routing (Sidebar -> Main View).
*   **Actions:**
    *   Utilize `QWidget.setTabOrder(widget_a, widget_b)` extensively in view and dialog constructors.
    *   Ensure focus returns to logical entry points upon view switches or dialog closures.

## Pass 3: Accessibility Metadata
*   **Objective:** Provide meaningful context to screen reader software.
*   **Target Components:**
    *   Sidebar navigation items.
    *   Progress bars and status text.
    *   Icon-only buttons.
    *   Error messages and alerts.
*   **Actions:**
    *   Implement `setAccessibleName()` for all interactive widgets.
    *   Implement `setAccessibleDescription()` for complex components like `StatCard`.
    *   Ensure dynamic text updates (like progress or current file) emit accessibility update events or change accessible descriptions.

## Pass 4: Tooltips and Disabled States
*   **Objective:** Standardize visual hints and inactive states.
*   **Target Components:**
    *   All buttons, particularly icon-only buttons.
    *   Disabled actions (e.g., Export button before a scan completes).
*   **Actions:**
    *   Audit and apply `setToolTip()` uniformly across the UI.
    *   Update `theme_manager.py` stylesheets to ensure `:disabled` pseudo-states have sufficient contrast ratio while remaining clearly visually distinct from active states.

## Pass 5: High DPI and High Contrast Scaling
*   **Objective:** Prevent layout breakage at >100% scale and ensure readability in high contrast.
*   **Target Components:**
    *   `theme_manager.py` (Stylesheets).
    *   Hardcoded widget sizes (e.g., `setFixedHeight(100)`).
*   **Actions:**
    *   Replace fixed `px` values in stylesheets and Python files with DPI-aware calculations (e.g., multiplying by a `scale_factor` derived from logical DPI).
    *   Test and adjust `border-radius` and padding attributes which often tear at fractional scaling factors (125%, 150%, 175%).
    *   Ensure background and foreground colors maintain high contrast when OS-level high contrast themes are active.

## Pass 6: Validation
*   **Objective:** Confirm all modifications meet the exit criteria without introducing regressions.
*   **Target Components:** Entire application.
*   **Actions:**
    *   Execute the checklist defined in `validation.md`.
    *   Run static analysis (`flake8`, `vulture`) to ensure code quality.
    *   Verify cross-platform compilation behavior.
