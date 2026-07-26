# Export Implementation Specifications

Version: 1.2
Last Updated: 2026-07-19
Sprint: Sprint 4
Status: Ready for Implementation
Prepared By: Gemini Analysis
Consumer: Claude Code
Architecture: Frozen

## UI-007: Export Center - Source Panel Adaptive Sizing
**Priority**: P1
**Estimated Time**: 20 min
**Risk**: Low
**Dependencies**: None

### Verified Facts
- Table forces `MinimumHeight(300)`, expanding dialog unnecessarily.

### Recommendations
- Table dynamically heights itself up to a max of 5 rows, then scrolls.

### Implementation Plan
- **Files**: `app/ui/dialogs/export_panels.py`
- **Action**: Remove `table.setMinimumHeight(300)`. Calculate height dynamically based on model rows (max 5) and set min/max height explicitly on the table.

### Known Unknowns
- Internal layout size constraints might conflict. If layout breaks: STOP.

### Definition of Done
✓ Code builds
✓ Tests pass
✓ Manual verification complete
✓ No architecture changes

---

## UI-008: Export Center - Destination Selector
**Priority**: P1
**Estimated Time**: 30 min
**Risk**: Low
**Dependencies**: Depends on Export Dialog base.

### Verified Facts
- Only allows folder selection; generates filename opaquely. Uses `QFileDialog.getExistingDirectory`.

### Recommendations
- Uses standard `Save As` dialog allowing full path/filename customization.

### Implementation Plan
- **Files**: `app/ui/dialogs/export_dialog.py`
- **Action**: Rename `_folder_edit` to `_path_edit`. Label "Save As". Use `QFileDialog.getSaveFileName` pre-populated with the generated default filename. Update `_on_accept` to use the path literally. Add listeners for format changes to update file extension.

### Definition of Done
✓ Code builds
✓ Tests pass
✓ Manual verification complete
✓ No architecture changes
