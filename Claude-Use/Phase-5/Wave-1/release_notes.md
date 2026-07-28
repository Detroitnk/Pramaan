# Engineering Release Notes: Phase 5 Wave 1

## What Wave 1 Changes
Wave 1 focuses strictly on Accessibility and UX Polish. The core functional logic (hasher, scanner, algorithms) remains untouched. The primary modifications are:
*   **Accessibility API Integration:** Extensive injection of `setAccessibleName()`, `setAccessibleDescription()`, and `setToolTip()` across all custom UI components and dialogs to support screen readers.
*   **Focus and Tab Order:** Explicit definitions of `Qt.FocusPolicy` and `QWidget.setTabOrder()` to guarantee 100% keyboard navigability, replacing reliance on default layout-based tab loops.
*   **Scalability Adjustments:** Replacement of hardcoded pixel sizes with DPI-aware relative scaling mechanisms in `theme_manager.py` and widget layouts to support up to 200% OS scaling.
*   **Visual State Normalization:** Standardization of focus rings and disabled-state styling across Light and Dark themes to ensure WCAG-compliant contrast ratios.

## Expected Risks
*   **High DPI Layout Tearing:** Modifying fixed sizes (`px`) into relative units might cause minor layout shifting, unexpected text truncation, or jagged borders on fractional scale factors (125%, 175%).
*   **Event Handling Collisions:** Overriding `keyPressEvent` on custom widgets (like `StatCard`) to support keyboard activation (Space/Enter) might inadvertently block standard Qt event propagation if not handled carefully.
*   **Theme Regressions:** Updates to the central stylesheets in `theme_manager.py` risk regressing the Phase 4 premium UI aesthetic. Specifically, aggressive focus rings might look out of place if applied universally.

## Rollback Strategy
Since Wave 1 modifications are purely UI and metadata-based with no backend architectural changes, the rollback strategy is straightforward:
1.  **Immediate Reversion:** Revert the Git branch to the pre-Wave 1 baseline commit (`Phase 4.5 — UI Cleanup & Release Validation`).
2.  **State Preservation:** No configuration schema or local database structures are altered in Wave 1, so local user states and preferences will not be corrupted or require migration during a rollback.
3.  **Targeted Reverts:** If a specific DPI fix causes a severe layout break, we can selectively revert `theme_manager.py` while retaining the accessible metadata (`setAccessibleName` etc.) in individual views.

## Regression Areas to Monitor
QA and engineering should closely monitor the following areas post-implementation:
*   **Dashboard Interactive Cards:** Verify that keyboard event overrides on `StatCard` do not fire multiple times or misroute signals.
*   **Complex Dialogs:** Specifically `ExportDialog` and `HashDetailsDialog`, as their dynamic internal widget structures make explicit tab ordering brittle if underlying data updates.
*   **MacOS / Windows Parity:** Qt handles accessibility hooks and high DPI scaling differently between Cocoa and Windows APIs. Ensure the changes do not degrade the experience on one platform to satisfy the other.
*   **Sidebar Navigation:** Ensure the custom styled sidebar buttons still accept focus and don't visually glitch when receiving the newly styled focus rings.
