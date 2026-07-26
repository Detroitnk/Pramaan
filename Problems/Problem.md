# PRAMAAN Export Engine / FolderHash Desktop - Implementation Specifications

======================================================================
PROJECT CONTEXT
======================================================================
Project: PRAMAAN Export Engine / FolderHash Desktop
Priority: System Stability, Implementation Accuracy, Forensic Correctness, Minimal Risk, Architecture Preservation
Architecture is frozen. Never redesign the architecture unless explicitly requested.
Never recommend rewrites or refactoring unless absolutely required.

======================================================================
UI-001: Dialog Architecture (Centering)
======================================================================

======================================================================
CLAUDE IMPLEMENTATION BUDGET
======================================================================
Analysis: <5%
Implementation: 70%
Testing: 20%
Reporting: 5%

Analysis already completed.
Do NOT search for alternative solutions.
Do NOT evaluate architecture.
Do NOT inspect unrelated modules.
Only verify the supplied anchors still exist.
If they match:
Implement.
Otherwise:
STOP.

======================================================================
FACTS
======================================================================
- Qt natively centers a `QDialog` over its `parentWidget()` when `setVisible(true)` is called.
- In the PRAMAAN codebase, dialogs are instantiated directly by the active view or component.
- `ExportDialog` is invoked without passing a `parent` argument.
- `CompletionDialog` explicitly calculates geometry and calls `self.move()`.
- Static dialog methods (`QFileDialog`, `QInputDialog`) receive `self` (inner widgets), centering them on narrow sidebars or inner layouts instead of the full application.

======================================================================
INFERENCES
======================================================================
- Because `ScanView` and `Sidebar` are child widgets, passing `self` to a dialog forces Qt to center on the inner widget's bounds. To center globally, `self.window()` must be passed.
- `QApplication.activeWindow()` introduces race conditions. Passing `self.window()` explicitly is idiomatic and safe.

======================================================================
RECOMMENDATIONS
======================================================================
- Enforce passing `self.window()` (or `self` from `MainWindow`) for dialog constructors and static dialog methods.
- Remove legacy `.move()` coordinate overrides in `CompletionDialog` to restore native Qt behaviour.

======================================================================
IMPLEMENTATION PLAN
======================================================================

1. Current behaviour:
Dialogs exhibit inconsistent positioning (OS defaults, manual overrides, or off-center on sub-widgets).

2. Expected behaviour:
All dialogs natively center on the primary application window (`MainWindow`).

3. Root cause:
Callers pass localized widgets (`self`) instead of the top-level window (`self.window()`), or omit parents entirely. `CompletionDialog` has legacy manual `move()` overrides.

4. Evidence proving root cause:
Evidence ↓ 
Code snippet (`dialog = ExportDialog(session=session)`) ↓ 
Call chain (`main_window.py -> _on_open_export_center`) ↓ 
Observed runtime behavior (Dialog spawns uncentered on desktop) ↓ 
Root Cause (Missing parent injection) ↓ 
Why this implementation fixes it (Adding parent=self invokes Qt native centering).

5. Exact files:
- `app/ui/main_window.py`
- `app/ui/dialogs/completion_dialog.py`
- `app/ui/views/scan_view.py`
- `app/ui/views/verify_view.py`
- `app/ui/views/settings_pages/export_verify_page.py`
- `app/ui/components/sidebar.py`

6. Exact classes:
`MainWindow`, `CompletionDialog`, `ScanView`, `VerifyView`, `ExportVerifyPage`, `Sidebar`

7. Exact methods:
`_on_open_export_center`, `show_dialog`, `_browse_folder`, `_browse_target`, `_browse_export_folder`, `rename_pinned_folder`, etc.

8. Exact insertion points:

9. Current code structure & 10. Desired logic:

**Fix 1: ExportDialog Instantiation (`app/ui/main_window.py`)**
*Current:*
```python
        dialog = ExportDialog(
            session=session,
```
*Desired:*
```python
        dialog = ExportDialog(
            session=session,
            parent=self,
```

**Fix 2: CompletionDialog Instantiation (`app/ui/views/scan_view.py`)**
*Current:*
```python
        self._completion_dialog = CompletionDialog(self, config_service=self._config_service)
```
*Desired:*
```python
        self._completion_dialog = CompletionDialog(self.window(), config_service=self._config_service)
```

**Fix 3: CompletionDialog Refactor (`app/ui/dialogs/completion_dialog.py`)**
*Current:*
```python
        self.adjustSize()
        
        parent = self.parentWidget()
        if parent:
            parent_window = parent.window()
            parent_geom = parent_window.geometry()
            dialog_geom = self.geometry()
            
            global_x = parent_geom.x() + (parent_geom.width() - dialog_geom.width()) // 2
            global_y = parent_geom.y() + (parent_geom.height() - dialog_geom.height()) // 2
            self.move(global_x, global_y)
```
*Desired:* Delete the `parentWidget()` block entirely. (Leave `self.adjustSize()`).

**Fix 4: Sub-Widget Dialogs (Various Views)**
*Current:*
```python
dialog = HashDetailsDialog(result, self)
ErrorDialog.show_error(self, ...)
path = QFileDialog.getExistingDirectory(self, ...)
new_name, ok = QInputDialog.getText(self, ...)
```
*Desired:*
```python
dialog = HashDetailsDialog(result, self.window())
ErrorDialog.show_error(self.window(), ...)
path = QFileDialog.getExistingDirectory(self.window(), ...)
new_name, ok = QInputDialog.getText(self.window(), ...)
```

11. Implementation scope:
Confined strictly to caller-side parent injection and removing `move()` in `CompletionDialog`.

12. Files that MUST NOT change:
Do NOT modify custom dialog `__init__` signatures. Do NOT introduce a `DialogManager`.

13. Risk matrix:
| Area | Risk |
|---|---|
| UI | Low |
| Export | None |
| Architecture | None |

14. Acceptance criteria:
- All dialogs snap to center of full application window.
- `ExportDialog` no longer spawns on desktop.
- `CompletionDialog` scales on multi-monitor natively.

15. Verification Matrix:
| Test | Expected |
|---|---|
| Unit Tests | Pass |
| UI Opens | Pass |
| Layout | Centered Globally |
| Regression | None |

16. Manual verification:
Open sidebar rename prompt. Ensure it centers over the whole app. Complete a synthetic scan and verify CompletionDialog centers correctly.

17. Expected implementation size:
EXPECTED DIFF
Production Files: 6
Production LOC: +6 -15
Tests Added: 0
Public APIs: 0
Architecture: UNCHANGED
Dependencies: UNCHANGED
Performance: UNCHANGED

18. Confidence level:
Root cause: 100%. Implementation: 100%.

19. Case Determination:
CASE A (Internal implementation only).

20. Preconditions:
PRECONDITIONS
Claude must first verify:
✓ Anchor code unchanged (`QFileDialog.getExistingDirectory(self,` etc)
If any fail: STOP

21. Rollback Plan:
Rollback
If regression occurs: Revert only modified UI files. No data migration. No config changes.

22. Dependencies:
Requires: NONE

23. Explicit STOP conditions:
If preconditions fail, or anchors do not match: STOP.

24. Decision log:
Rejected | DialogManager | Reason | Requires refactoring all view dependencies (violates frozen architecture).
Selected | `self.window()` | Reason | Idiomatic, native Qt approach, minimal diff.


======================================================================
UI-002: Menu Architecture
======================================================================

======================================================================
CLAUDE IMPLEMENTATION BUDGET
======================================================================
Analysis: <5%
Implementation: 70%
Testing: 20%
Reporting: 5%

Analysis already completed. Do NOT evaluate architecture. Only verify anchors match.

======================================================================
FACTS
======================================================================
- The `View` menu is hardcoded to only include `Dashboard (Alt+1)` and `Scan (Alt+2)`.
- Primary application navigation is centralized in `app.constants.NAV_ITEMS` (contains 6 core views).
- `Settings` lacks a standard OS shortcut (`Ctrl+,`) in the File menu.

======================================================================
INFERENCES
======================================================================
- The menu system suffered drift as the app grew. Hardcoding views duplicates logic and drops keyboard accelerators (Alt+3, Alt+4) for newer views.

======================================================================
RECOMMENDATIONS
======================================================================
- Dynamically build the View menu from `NAV_ITEMS` using a lambda with a default capture (`v=view_id`). Add `Settings (Ctrl+,)` to File menu.

======================================================================
IMPLEMENTATION PLAN
======================================================================

1. Current behaviour: View menu is missing 4 core views. Settings has no global shortcut.
2. Expected behaviour: View menu mirrors `NAV_ITEMS`. `Settings` is bound to `Ctrl+,`.
3. Root cause: Hardcoded menu population logic.
4. Evidence proving root cause:
Evidence ↓ Code snippet (`view_menu.addAction(...)`) ↓ Call chain (`_build_menus`) ↓ Observed runtime behavior (Missing views) ↓ Root Cause (Hardcoding) ↓ Fix (Dynamic loop).

5. Exact files: `app/ui/main_window.py`
6. Exact classes: `MainWindow`
7. Exact methods: `_build_menus`
8. Exact insertion point:

9. Current code structure & 10. Desired logic:

**Insertion Point A: Imports**
*Current:*
```python
from app.constants import (
    VIEW_DASHBOARD,
```
*Desired:*
```python
from app.constants import (
    NAV_ITEMS,
    VIEW_DASHBOARD,
```

**Insertion Point B: File Menu**
*Current:*
```python
        self._add_action(file_menu, "Open Folder...", self._on_open_folder, "Ctrl+O")
        file_menu.addSeparator()
        self._add_action(file_menu, "Exit", self.close, "Ctrl+Q")
```
*Desired:*
```python
        self._add_action(file_menu, "Open Folder...", self._on_open_folder, "Ctrl+O")
        file_menu.addSeparator()
        self._add_action(file_menu, "Settings", lambda: self.navigate(VIEW_SETTINGS), "Ctrl+,")
        file_menu.addSeparator()
        self._add_action(file_menu, "Exit", self.close, "Ctrl+Q")
```

**Insertion Point C: View Menu**
*Current:*
```python
        view_menu = menubar.addMenu("&View")
        self._add_action(view_menu, "Dashboard", lambda: self.navigate(VIEW_DASHBOARD), "Alt+1")
        self._add_action(view_menu, "Scan", lambda: self.navigate(VIEW_SCAN), "Alt+2")
```
*Desired:*
```python
        view_menu = menubar.addMenu("&View")
        for idx, (view_id, label) in enumerate(NAV_ITEMS, start=1):
            shortcut = f"Alt+{idx}" if idx <= 9 else None
            self._add_action(view_menu, label, lambda v=view_id: self.navigate(v), shortcut)
```

11. Implementation scope: Only `MainWindow._build_menus()`.
12. Files that MUST NOT change: `app/constants.py`, `Sidebar`.

13. Risk matrix:
| Area | Risk |
|---|---|
| UI | Low |
| Architecture | None |

14. Acceptance criteria: View Menu contains 6 items. Ctrl+, loads Settings. Alt+4 loads Export.
15. Verification Matrix:
| Test | Expected |
|---|---|
| UI Opens | Pass |
| Alt+4 | Swaps to Export |
| Ctrl+, | Swaps to Settings |

16. Manual verification: Press `Ctrl+,` to test swap. Iterate `Alt+1` through `Alt+6`.

17. Expected implementation size:
EXPECTED DIFF
Production Files: 1
Production LOC: +7 -2
Tests Added: 0
Architecture: UNCHANGED

18. Confidence level: 100%.
19. Case Determination: CASE A.

20. Preconditions:
PRECONDITIONS
Claude must first verify: ✓ `_build_menus` method exists ✓ `NAV_ITEMS` exists in constants. If any fail: STOP

21. Rollback Plan: Revert `main_window.py`.
22. Dependencies: Requires: NONE.
23. Explicit STOP conditions: If anchors do not match: STOP.

24. Decision log:
Rejected | Update hardcoded lists | Reason | Future drift risk.
Selected | Dynamic generation via NAV_ITEMS | Reason | Ensures 100% parity with Sidebar.


======================================================================
UI-003: Duplicate Page - Action Paralysis
======================================================================

======================================================================
CLAUDE IMPLEMENTATION BUDGET
======================================================================
Analysis: <5%, Implementation: 70%, Testing: 20%, Reporting: 5%
Analysis already completed. Implement directly.

======================================================================
FACTS
======================================================================
- The duplicates files table (`_files_table`) is strictly read-only.
- Clicking or right-clicking a file does nothing.

======================================================================
INFERENCES
======================================================================
- Investigators require context actions (Copy Path, Open Folder) to verify duplicate findings. Without it, the UI is a dead-end.

======================================================================
RECOMMENDATIONS
======================================================================
- Add a context menu with "Copy Path", "Copy Hash", and "Open File Location". Bind double-click to open file location.

======================================================================
IMPLEMENTATION PLAN
======================================================================
1. Current behaviour: Read-only duplicate tables.
2. Expected behaviour: Right-click context menu and double-click opening on rows.
3. Root cause: Signals `customContextMenuRequested` / `doubleClicked` are not connected.
4. Evidence proving root cause: Missing signal connections in `__init__`.

5. Exact files: `app/ui/views/duplicates_view.py`
6. Exact classes: `DuplicatesView`
7. Exact methods: `__init__`, `_on_file_context_menu` (NEW), `_on_file_double_clicked` (NEW)
8. Exact insertion point: Post-initialization of `self._files_table`.

9. Current code structure & 10. Desired logic:

*Desired Additions:*
```python
# In __init__:
self._files_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
self._files_table.customContextMenuRequested.connect(self._on_file_context_menu)
self._files_table.doubleClicked.connect(self._on_file_double_clicked)

# New methods:
def _on_file_double_clicked(self, index: QModelIndex) -> None:
    # Get path from model and open with QDesktopServices
    # Assuming path is in a specific column or data role
    pass # Provide exact implementation for QDesktopServices.openUrl(QUrl.fromLocalFile(dir))

def _on_file_context_menu(self, pos: QPoint) -> None:
    # Spawn QMenu, add actions for Copy Path, Copy Hash, Open Location
    pass
```
(Implementation detail: Use standard PyQt6 clipboard and desktop services).

11. Implementation scope: Only `duplicates_view.py`.
12. Files that MUST NOT change: Backend models.

13. Risk matrix: UI (Low).
14. Acceptance criteria: Right-clicking spawns menu. Double-clicking opens explorer.
15. Verification Matrix: UI Opens (Pass), Regression (None).
17. Expected implementation size: +30 LOC.
19. Case Determination: CASE A.
20. Preconditions: ✓ `_files_table` exists.
21. Rollback Plan: Revert `duplicates_view.py`.


======================================================================
UI-004: Duplicate Page - Harmful Terminology
======================================================================

======================================================================
CLAUDE IMPLEMENTATION BUDGET
======================================================================
Analysis: <5%, Implementation: 70%, Testing: 20%, Reporting: 5%

======================================================================
FACTS
======================================================================
- Redundant files labeled "Wasted space" using a warning color.

======================================================================
INFERENCES
======================================================================
- "Wasted space" and warning colors violate forensic read-only preservation principles (implying deletion is needed).

======================================================================
IMPLEMENTATION PLAN
======================================================================
1. Current behaviour: UI uses "Wasted space" and red/orange coloring.
2. Expected behaviour: "Redundant Bytes" with neutral text color.
3. Root cause: Hardcoded strings and `get_warning_color()` calls.
4. Exact files: `app/ui/components/duplicates_table.py`, `app/ui/views/duplicates_view.py`

9. Current code structure & 10. Desired logic:
Rename occurrences of "Wasted space" to "Redundant Bytes".
Rename "X wasted" to "X redundant".
In `duplicates_table.py`, remove the `ForegroundRole` returning a warning color for `COL_WASTED`.

17. Expected implementation size: +5 -10 LOC.
19. Case Determination: CASE A.


======================================================================
UI-005: Duplicate Page - Broken Empty State
======================================================================

======================================================================
CLAUDE IMPLEMENTATION BUDGET
======================================================================
Analysis: <5%, Implementation: 70%, Testing: 20%, Reporting: 5%

======================================================================
IMPLEMENTATION PLAN
======================================================================
1. Current behaviour: Empty state says "Run a scan" but has no button.
2. Expected behaviour: A primary "Go to Scanner" button exists.
3. Root cause: Missing `QPushButton`.
4. Exact files: `app/ui/views/duplicates_view.py`, `app/ui/main_window.py`

9. Desired logic:
Add `QPushButton("Go to Scanner")` to `_empty_container` layout.
Create `scan_requested = pyqtSignal()` in `DuplicatesView`.
Emit it on button click.
In `main_window.py`, connect `duplicates_view.scan_requested` to `lambda: self.navigate(VIEW_SCAN)`.

17. Expected implementation size: +10 LOC.
19. Case Determination: CASE A.


======================================================================
UI-006: Duplicate Page - Suboptimal Space
======================================================================

======================================================================
CLAUDE IMPLEMENTATION BUDGET
======================================================================
Analysis: <5%, Implementation: 70%, Testing: 20%, Reporting: 5%

======================================================================
IMPLEMENTATION PLAN
======================================================================
1. Current behaviour: Splitter divides 50/50, causing Digest column to stretch excessively and Paths to clip.
2. Expected behaviour: Digest hugs content, Paths expand.
3. Root cause: `splitter.setStretchFactor(0, 1)` / `(1, 1)` and `Stretch` resize mode on Digest.
4. Exact files: `app/ui/views/duplicates_view.py`

9. Desired logic:
Set Digest column to `ResizeToContents`.
Set QSplitter stretch factors to heavily favor the files table (e.g. `splitter.setStretchFactor(0, 1)`, `splitter.setStretchFactor(1, 3)`).

17. Expected implementation size: +3 LOC.
19. Case Determination: CASE A.


======================================================================
UI-007: Export Center - Source Panel Adaptive Sizing
======================================================================

======================================================================
CLAUDE IMPLEMENTATION BUDGET
======================================================================
Analysis: <5%, Implementation: 70%, Testing: 20%, Reporting: 5%

======================================================================
IMPLEMENTATION PLAN
======================================================================
1. Current behaviour: Table forces `MinimumHeight(300)`, expanding dialog unnecessarily.
2. Expected behaviour: Table dynamically heights itself up to a max of 5 rows, then scrolls.
3. Root cause: Hardcoded `setMinimumHeight(300)` in `_create_preview_table`.
4. Exact files: `app/ui/dialogs/export_panels.py`

9. Desired logic:
Remove `table.setMinimumHeight(300)`.
Calculate height dynamically based on model rows (max 5) and set min/max height explicitly on the table.

17. Expected implementation size: +10 LOC -1.
19. Case Determination: CASE A.


======================================================================
UI-008: Export Center - Destination Selector
======================================================================

======================================================================
CLAUDE IMPLEMENTATION BUDGET
======================================================================
Analysis: <5%, Implementation: 70%, Testing: 20%, Reporting: 5%

======================================================================
IMPLEMENTATION PLAN
======================================================================
1. Current behaviour: Only allows folder selection; generates filename opaquely.
2. Expected behaviour: Uses standard `Save As` dialog allowing full path/filename customization.
3. Root cause: Uses `QFileDialog.getExistingDirectory`.
4. Exact files: `app/ui/dialogs/export_dialog.py`

9. Desired logic:
Rename `_folder_edit` to `_path_edit`. Label "Save As".
Use `QFileDialog.getSaveFileName` pre-populated with the generated default filename.
In `_on_accept`, consume `_path_edit.text()` literally instead of re-generating.
Listen for format changes to sync the file extension in `_path_edit`.

17. Expected implementation size: +25 -10 LOC.
19. Case Determination: CASE A.


======================================================================
SCAN-001: Single File Scan Support
======================================================================

======================================================================
CLAUDE IMPLEMENTATION BUDGET
======================================================================
Analysis: <5%, Implementation: 70%, Testing: 20%, Reporting: 5%

======================================================================
IMPLEMENTATION PLAN
======================================================================
1. Current behaviour: Strict folder-only scanning. `InvalidTargetError` on files.
2. Expected behaviour: Seamlessly handles either single file or folder.
3. Root cause: `FolderScanner` strictly asserts `is_dir()`.
4. Exact files: `app/ui/views/scan_view.py`, `app/services/scan_worker.py`, `app/ui/components/sidebar.py`

9. Desired logic:
**scan_worker.py:** Intercept single file target. Yield single `FileRecord` directly instead of instantiating `FolderScanner`.
**scan_view.py:** Bifurcate "Browse" button into "Browse Folder" and "Browse File". Use `getOpenFileName`.
**sidebar.py:** Security Patch: In `_open_folder(folder_path)`, if `p.is_file()`, use `p = p.parent` before calling `os.startfile` to prevent payload execution.

17. Expected implementation size: +30 LOC.
19. Case Determination: CASE A.


======================================================================
SET-001: Settings - General Page Fixes
======================================================================

======================================================================
CLAUDE IMPLEMENTATION BUDGET
======================================================================
Analysis: <5%, Implementation: 70%, Testing: 20%, Reporting: 5%

======================================================================
IMPLEMENTATION PLAN
======================================================================
1. Defect 1: Dead Language dropdown. Fix: Disable `_lang_combo`.
2. Defect 2: Recent Scans Limit doesn't apply immediately. Fix: Wire `_history_service.update_limit` to `config.updated` in `application.py`.
3. Defect 3: Dead Recent Locations limit. Fix: Remove from UI and Config.

Exact files: `app/ui/views/settings_pages/general_page.py`, `app/application.py`, `app/services/history_service.py`
Case Determination: CASE A.


======================================================================
SET-002: Settings - Scan Config Fixes
======================================================================

======================================================================
CLAUDE IMPLEMENTATION BUDGET
======================================================================
Analysis: <5%, Implementation: 70%, Testing: 20%, Reporting: 5%

======================================================================
IMPLEMENTATION PLAN
======================================================================
1. Defect 4: "Open Export Center" action does nothing.
Fix: In `scan_view.py`, handle `config.after_scan_action == AfterScanAction.OPEN_EXPORT` by emitting `self.navigate_requested.emit("export")`.

Exact files: `app/ui/views/scan_view.py`
Case Determination: CASE A.


======================================================================
SET-003: Settings - Export Verify Page Fixes
======================================================================

======================================================================
CLAUDE IMPLEMENTATION BUDGET
======================================================================
Analysis: <5%, Implementation: 70%, Testing: 20%, Reporting: 5%

======================================================================
IMPLEMENTATION PLAN
======================================================================
1. Defect 5: Export Naming Pattern ignored. Fix: Modify `generate_export_filename()` to use `.format()` on `config.export_naming_pattern`.
2. Defect 6: Manifest Author ignored. Fix: Pass `config.manifest_author` to the export rendering pipeline / manifest generator.
3. Defect 7: Save Verification History ignored. Fix: Disable/hide checkbox as feature doesn't exist.

Exact files: `app/services/export_service.py`, `folderhash/manifest.py`, `app/ui/views/settings_pages/export_verify_page.py`
Case Determination: CASE A.


======================================================================
SET-004: Settings - Performance Page Fixes
======================================================================

======================================================================
CLAUDE IMPLEMENTATION BUDGET
======================================================================
Analysis: <5%, Implementation: 70%, Testing: 20%, Reporting: 5%

======================================================================
IMPLEMENTATION PLAN
======================================================================
1. Defect 8: Worker threads/cache limit ignored. Fix: Inject limits into `ScanWorker` and `SessionCacheService`.
2. Defect 9: Telemetry ignored. Fix: Remove from UI.
3. Defect 10: Verbose diagnostic logging ignored until restart. Fix: Add listener to `config.updated` in `application.py` to call `logging.getLogger().setLevel` dynamically.

Exact files: `app/services/scan_worker.py`, `app/application.py`, `app/ui/views/settings_pages/performance_page.py`
Case Determination: CASE A.


======================================================================
ARCH-001: Timestamp Architecture Review
======================================================================

======================================================================
CLAUDE IMPLEMENTATION BUDGET
======================================================================
Analysis: <5%, Implementation: 0%, Testing: 0%, Reporting: 5%

======================================================================
FACTS
======================================================================
- Timestamps generated at 3 different lifecycle stages (Manifest, DTO, Renderer).
- Results in temporal drift (different timestamps in manifest vs footer).

======================================================================
INFERENCES
======================================================================
- UTC usage is correct for forensics.
- Temporal drift violates atomic snapshot requirement.

======================================================================
IMPLEMENTATION PLAN
======================================================================
Current behaviour: Drift in timestamps.
Expected behaviour: Single canonical UTC timestamp propagated through `RenderingContext`.
Case Determination: CASE B (Requires changing frozen interfaces).

**BLOCKER IDENTIFIED:** Modifying `RenderingContext` API violates the frozen architecture constraint for Sprint 4.
**Action:** STOP. Log as architectural debt. Do not modify frozen interfaces.

