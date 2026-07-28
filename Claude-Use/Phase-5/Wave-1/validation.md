# Phase 5 Wave 1 Validation Checklist

This checklist must be executed completely after all Wave 1 implementation is finalized.

## 1. Compile & Lint
- [ ] Run `python -m flake8 app folderhash tests`. Verify zero new errors.
- [ ] Run `python -m vulture app folderhash tests`. Verify zero dead code reports (excluding approved whitelists).
- [ ] Run `pytest tests/`. Verify 100% of existing tests pass.

## 2. Runtime
- [ ] Launch application: `python main.py`.
- [ ] Verify application starts without console exceptions.
- [ ] Verify switching views in the sidebar triggers no UI freezing.

## 3. Keyboard Navigation
- [ ] Press `Tab` repeatedly upon application start.
- [ ] Verify focus moves smoothly across the sidebar and into the active view.
- [ ] Use `Space` or `Enter` to activate the `Scan` card on the dashboard.
- [ ] Use `Shift+Tab` to navigate backward through the layout.
- [ ] Trigger a scan purely using the keyboard.
- [ ] Open Preferences via keyboard (`Ctrl+,` or tab navigation).

## 4. Tab Order
- [ ] Verify logical top-to-bottom, left-to-right tab order in `DashboardView`.
- [ ] Verify logical tab order in `ScanView` (Source -> Algo -> Start).
- [ ] Verify `HashDetailsDialog` has a closed tab loop (Hash 1 -> Hash 2 -> Copy -> Close -> Hash 1).
- [ ] Verify `ExportDialog` has a logical flow culminating in the `Export` and `Cancel` buttons.

## 5. Screen Reader & Accessibility Metadata
- [ ] Launch an OS screen reader (Narrator on Windows, VoiceOver on Mac).
- [ ] Tab to a `StatCard`. Verify Narrator reads the accessible description (e.g., "Files Hashed: 1,234").
- [ ] Tab to an icon-only button (e.g., 'Copy'). Verify Narrator reads the accessible name.
- [ ] Trigger an error dialog. Verify the screen reader reads the error text immediately upon focus shift.

## 6. Focus Visibility
- [ ] Tab through the application in Light Theme. Verify a highly visible focus ring outlines the currently focused element.
- [ ] Tab through the application in Dark Theme. Verify a highly visible, contrasting focus ring outlines the focused element.
- [ ] Verify custom elements (e.g., `StatCard`, Sidebar Buttons) display clear visual focus states.

## 7. High Contrast & Styling (Regression)
- [ ] Activate OS-level High Contrast mode (if available/supported by Qt).
- [ ] Verify all text remains legible.
- [ ] Verify disabled buttons (`Export` before scan) are clearly distinguishable from active buttons.
- [ ] Ensure tooltips display cleanly without clipping text in standard and dark themes.

## 8. High DPI Scaling
- [ ] Set OS Display scaling to **125%**. Restart application. Verify no layout clipping.
- [ ] Set OS Display scaling to **150%**. Restart application. Verify no layout clipping, and border-radiuses render smoothly.
- [ ] Set OS Display scaling to **175%**. Restart application. Verify icon scaling and text wrapping remain intact.
- [ ] Set OS Display scaling to **200%**. Restart application. Verify `StatCard` titles and `Hero` text do not overflow their containers.

## 9. Packaging
- [ ] Run the PyInstaller build script: `build.bat` (or equivalent).
- [ ] Verify the compiled standalone executable launches successfully.
- [ ] Test keyboard navigation on the compiled executable to ensure accessibility metadata was not stripped.

## 10. Regression
- [ ] Perform a full folder scan of a test directory. Verify results match expected baseline.
- [ ] Export results to JSON, CSV, and HTML. Verify formatting remains correct.
- [ ] Trigger an intentional error (e.g., scanning a non-existent path). Verify the error dialog renders correctly and does not crash the application.
