# UI Implementation Specifications

Version: 1.2
Last Updated: 2026-07-19
Sprint: Sprint 4
Status: Ready for Implementation
Prepared By: Gemini Analysis
Consumer: Claude Code
Architecture: Frozen

## UI-001: Dialog Architecture (Centering)
**Priority**: P1
**Estimated Time**: 15 min
**Risk**: Low
**Dependencies**: None
### Engineering Metadata
**Version**: 1.2
**Last Updated**: 2026-07-19
**Sprint**: Sprint 4
**Status**: Ready for Implementation
**Prepared By**: Gemini Analysis
**Consumer**: Claude Code
**Architecture**: Frozen
**Owner**: Unassigned
**Reviewer**: Unassigned
**Approver**: Unassigned
**Issue Status**: READY
### Issue Relationships
**Blocks**: None
**Blocked By**: None
**Related Issues**: None

### Success Metrics
- 100% centered on MainWindow

### Verified Facts
- Qt natively centers a `QDialog` over its `parentWidget()` when `setVisible(true)` is called.
- In the PRAMAAN codebase, dialogs are instantiated directly by the active view or component.
- `ExportDialog` is invoked without passing a `parent` argument.
- `CompletionDialog` explicitly calculates geometry and calls `self.move()`.
- Static dialog methods (`QFileDialog`, `QInputDialog`) receive `self` (inner widgets), centering them on narrow sidebars or inner layouts instead of the full application.

### Inferences
- Because `ScanView` and `Sidebar` are child widgets, passing `self` to a dialog forces Qt to center on the inner widget's bounds. To center globally, `self.window()` must be passed.
- `QApplication.activeWindow()` introduces race conditions. Passing `self.window()` explicitly is idiomatic and safe.

### Recommendations
- Enforce passing `self.window()` (or `self` from `MainWindow`) for dialog constructors and static dialog methods.
- Remove legacy `.move()` coordinate overrides in `CompletionDialog` to restore native Qt behaviour.

### Implementation Plan
1. **Current behaviour**: Dialogs exhibit inconsistent positioning (OS defaults, manual overrides, or off-center on sub-widgets).
2. **Expected behaviour**: All dialogs natively center on the primary application window (`MainWindow`).
3. **Root cause**: Callers pass localized widgets (`self`) instead of the top-level window (`self.window()`), or omit parents entirely. `CompletionDialog` has legacy manual `move()` overrides.
4. **Evidence**: Missing parent injection causes dialogs to spawn uncentered. Adding `parent=self` or `self.window()` invokes Qt native centering.
5. **Exact files**:
   - `app/ui/main_window.py`
   - `app/ui/dialogs/completion_dialog.py`
   - `app/ui/views/scan_view.py`
   - `app/ui/views/verify_view.py`
   - `app/ui/views/settings_pages/export_verify_page.py`
   - `app/ui/components/sidebar.py`
6. **Exact classes**: `MainWindow`, `CompletionDialog`, `ScanView`, `VerifyView`, `ExportVerifyPage`, `Sidebar`
7. **Exact methods**: `_on_open_export_center`, `show_dialog`, `_browse_folder`, `_browse_target`, `_browse_export_folder`, `rename_pinned_folder`, etc.
8. **Insertion / Changes**:
   *Fix 1: ExportDialog Instantiation (`app/ui/main_window.py`)*
   Add `parent=self` to `ExportDialog` instantiation.
   *Fix 2: CompletionDialog Instantiation (`app/ui/views/scan_view.py`)*
   Pass `self.window()` to `CompletionDialog`.
   *Fix 3: CompletionDialog Refactor (`app/ui/dialogs/completion_dialog.py`)*
   Delete the `parentWidget()` block related to `self.move()`. Leave `self.adjustSize()`.
   *Fix 4: Sub-Widget Dialogs (Various Views)*
   Replace `self` with `self.window()` in `HashDetailsDialog`, `ErrorDialog`, `QFileDialog`, `QInputDialog` calls.

### Known Unknowns
- Anchor may differ slightly.
- Exact method names may have changed.
- If encountered: STOP.

### Definition of Done
✓ Code builds
✓ Tests pass
✓ Manual verification complete (Dialogs snap to center of app)
✓ No architecture changes

---

### Engineering Review
**Verified By**: Claude Code
**Reviewed By**: Gemini
**Approved By**: Project Owner

### Implementation Review
- [ ] Root cause verified
- [ ] Anchor verified
- [ ] Minimal diff
- [ ] No architecture change
- [ ] Tests passed
- [ ] Manual verification
- [ ] Regression complete
- [ ] Documentation updated
- [ ] Ready for merge

## UI-002: Menu Architecture
**Priority**: P2
**Estimated Time**: 10 min
**Risk**: Low
**Dependencies**: None
### Engineering Metadata
**Version**: 1.2
**Last Updated**: 2026-07-19
**Sprint**: Sprint 4
**Status**: Ready for Implementation
**Prepared By**: Gemini Analysis
**Consumer**: Claude Code
**Architecture**: Frozen
**Owner**: Unassigned
**Reviewer**: Unassigned
**Approver**: Unassigned
**Issue Status**: READY
### Issue Relationships
**Blocks**: None
**Blocked By**: None
**Related Issues**: None

### Verified Facts
- The `View` menu is hardcoded to only include `Dashboard (Alt+1)` and `Scan (Alt+2)`.
- Primary application navigation is centralized in `app.constants.NAV_ITEMS` (contains 6 core views).
- `Settings` lacks a standard OS shortcut (`Ctrl+,`) in the File menu.

### Inferences
- The menu system suffered drift as the app grew. Hardcoding views duplicates logic and drops keyboard accelerators.

### Recommendations
- Dynamically build the View menu from `NAV_ITEMS` using a lambda with a default capture (`v=view_id`). Add `Settings (Ctrl+,)` to File menu.

### Implementation Plan
- **Files**: `app/ui/main_window.py` (Class `MainWindow`, Method `_build_menus`)
- **Action**: Import `NAV_ITEMS`. Add `Settings` to File menu with `Ctrl+,` shortcut mapping to `VIEW_SETTINGS`. Replace `view_menu` hardcoded items with loop over `NAV_ITEMS` assigning `Alt+X` shortcuts.

### Known Unknowns
- `NAV_ITEMS` may not be present in `app.constants` as expected. If missing: STOP.

### Definition of Done
✓ Code builds
✓ Tests pass
✓ Manual verification complete (Menu updates)
✓ No architecture changes

---

### Engineering Review
**Verified By**: Claude Code
**Reviewed By**: Gemini
**Approved By**: Project Owner

### Implementation Review
- [ ] Root cause verified
- [ ] Anchor verified
- [ ] Minimal diff
- [ ] No architecture change
- [ ] Tests passed
- [ ] Manual verification
- [ ] Regression complete
- [ ] Documentation updated
- [ ] Ready for merge

## UI-003: Duplicate Page - Action Paralysis
**Priority**: P2
**Estimated Time**: 20 min
**Risk**: Low
**Dependencies**: None
### Engineering Metadata
**Version**: 1.2
**Last Updated**: 2026-07-19
**Sprint**: Sprint 4
**Status**: Ready for Implementation
**Prepared By**: Gemini Analysis
**Consumer**: Claude Code
**Architecture**: Frozen
**Owner**: Unassigned
**Reviewer**: Unassigned
**Approver**: Unassigned
**Issue Status**: READY
### Issue Relationships
**Blocks**: None
**Blocked By**: None
**Related Issues**: None

### Success Metrics
- Context menu available
- Maximum 3 clicks to reach primary actions

### Verified Facts
- The duplicates files table (`_files_table`) is strictly read-only. Clicking or right-clicking a file does nothing.

### Inferences
- Investigators require context actions (Copy Path, Open Folder) to verify duplicate findings. Without it, the UI is a dead-end.

### Recommendations
- Add a context menu with "Copy Path", "Copy Hash", and "Open File Location". Bind double-click to open file location.

### Implementation Plan
- **Files**: `app/ui/views/duplicates_view.py`
- **Classes/Methods**: `DuplicatesView` (`__init__`, `_on_file_context_menu`, `_on_file_double_clicked`)
- **Action**: Set context menu policy to `CustomContextMenu`. Connect signals. Implement logic to extract path and open via `QDesktopServices`.

### Definition of Done
✓ Code builds
✓ Tests pass
✓ Manual verification complete
✓ No architecture changes

---

### Engineering Review
**Verified By**: Claude Code
**Reviewed By**: Gemini
**Approved By**: Project Owner

### Implementation Review
- [ ] Root cause verified
- [ ] Anchor verified
- [ ] Minimal diff
- [ ] No architecture change
- [ ] Tests passed
- [ ] Manual verification
- [ ] Regression complete
- [ ] Documentation updated
- [ ] Ready for merge

## UI-004: Duplicate Page - Harmful Terminology
**Priority**: P3
**Estimated Time**: 5 min
**Risk**: Low
### Engineering Metadata
**Version**: 1.2
**Last Updated**: 2026-07-19
**Sprint**: Sprint 4
**Status**: Ready for Implementation
**Prepared By**: Gemini Analysis
**Consumer**: Claude Code
**Architecture**: Frozen
**Owner**: Unassigned
**Reviewer**: Unassigned
**Approver**: Unassigned
**Issue Status**: READY
### Issue Relationships
**Blocks**: None
**Blocked By**: None
**Related Issues**: None

### Success Metrics
- Context menu available
- Maximum 3 clicks to reach primary actions

### Implementation Plan
- **Files**: `app/ui/components/duplicates_table.py`, `app/ui/views/duplicates_view.py`
- **Action**: Rename "Wasted space" to "Redundant Bytes". Remove the `ForegroundRole` returning a warning color for `COL_WASTED`.

### Definition of Done
✓ Code builds
✓ Tests pass
✓ Manual verification complete
✓ No architecture changes

---

### Engineering Review
**Verified By**: Claude Code
**Reviewed By**: Gemini
**Approved By**: Project Owner

### Implementation Review
- [ ] Root cause verified
- [ ] Anchor verified
- [ ] Minimal diff
- [ ] No architecture change
- [ ] Tests passed
- [ ] Manual verification
- [ ] Regression complete
- [ ] Documentation updated
- [ ] Ready for merge

## UI-005: Duplicate Page - Broken Empty State
**Priority**: P2
**Estimated Time**: 10 min
**Risk**: Low
### Engineering Metadata
**Version**: 1.2
**Last Updated**: 2026-07-19
**Sprint**: Sprint 4
**Status**: Ready for Implementation
**Prepared By**: Gemini Analysis
**Consumer**: Claude Code
**Architecture**: Frozen
**Owner**: Unassigned
**Reviewer**: Unassigned
**Approver**: Unassigned
**Issue Status**: READY
### Issue Relationships
**Blocks**: None
**Blocked By**: None
**Related Issues**: None

### Success Metrics
- Context menu available
- Maximum 3 clicks to reach primary actions

### Implementation Plan
- **Files**: `app/ui/views/duplicates_view.py`, `app/ui/main_window.py`
- **Action**: Add `QPushButton("Go to Scanner")` to `_empty_container`. Connect click to new `scan_requested` signal. In `main_window.py`, connect this signal to `self.navigate(VIEW_SCAN)`.

### Definition of Done
✓ Code builds
✓ Tests pass
✓ Manual verification complete
✓ No architecture changes

---

### Engineering Review
**Verified By**: Claude Code
**Reviewed By**: Gemini
**Approved By**: Project Owner

### Implementation Review
- [ ] Root cause verified
- [ ] Anchor verified
- [ ] Minimal diff
- [ ] No architecture change
- [ ] Tests passed
- [ ] Manual verification
- [ ] Regression complete
- [ ] Documentation updated
- [ ] Ready for merge

## UI-006: Duplicate Page - Suboptimal Space
**Priority**: P3
**Estimated Time**: 5 min
**Risk**: Low
### Engineering Metadata
**Version**: 1.2
**Last Updated**: 2026-07-19
**Sprint**: Sprint 4
**Status**: Ready for Implementation
**Prepared By**: Gemini Analysis
**Consumer**: Claude Code
**Architecture**: Frozen
**Owner**: Unassigned
**Reviewer**: Unassigned
**Approver**: Unassigned
**Issue Status**: READY
### Issue Relationships
**Blocks**: None
**Blocked By**: None
**Related Issues**: None

### Success Metrics
- Context menu available
- Maximum 3 clicks to reach primary actions

### Implementation Plan
- **Files**: `app/ui/views/duplicates_view.py`
- **Action**: Set Digest column to `ResizeToContents`. Adjust `QSplitter` stretch factors to heavily favor the files table.

### Definition of Done
✓ Code builds
✓ Tests pass
✓ Manual verification complete
✓ No architecture changes

### Engineering Review
**Verified By**: Claude Code
**Reviewed By**: Gemini
**Approved By**: Project Owner

### Implementation Review
- [ ] Root cause verified
- [ ] Anchor verified
- [ ] Minimal diff
- [ ] No architecture change
- [ ] Tests passed
- [ ] Manual verification
- [ ] Regression complete
- [ ] Documentation updated
- [ ] Ready for merge
