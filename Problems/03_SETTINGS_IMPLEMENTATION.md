# Settings Implementation Specifications

Version: 1.2
Last Updated: 2026-07-19
Sprint: Sprint 4
Status: Ready for Implementation
Prepared By: Gemini Analysis
Consumer: Claude Code
Architecture: Frozen

## SET-001: Settings - General Page Fixes
**Priority**: P2
**Estimated Time**: 15 min
**Risk**: Low
**Dependencies**: None

### Implementation Plan
- **Files**: `app/ui/views/settings_pages/general_page.py`, `app/application.py`, `app/services/history_service.py`
- **Action**: 
  1. Disable `_lang_combo`. 
  2. Wire `_history_service.update_limit` to `config.updated` in `application.py`.
  3. Remove Recent Locations limit from UI and Config.

### Definition of Done
✓ Code builds
✓ Tests pass
✓ Manual verification complete
✓ No architecture changes

---

## SET-002: Settings - Scan Config Fixes
**Priority**: P2
**Estimated Time**: 15 min
**Risk**: Low
**Dependencies**: None

### Implementation Plan
- **Files**: `app/ui/views/scan_view.py`
- **Action**: Handle `config.after_scan_action == AfterScanAction.OPEN_EXPORT` by emitting `self.navigate_requested.emit("export")`.

### Definition of Done
✓ Code builds
✓ Tests pass
✓ Manual verification complete
✓ No architecture changes

---

## SET-003: Settings - Export Verify Page Fixes
**Priority**: P1
**Estimated Time**: 20 min
**Risk**: Medium
**Dependencies**: Depends on Export Pipeline

### Implementation Plan
- **Files**: `app/services/export_service.py`, `folderhash/manifest.py`, `app/ui/views/settings_pages/export_verify_page.py`
- **Action**:
  1. Modify `generate_export_filename()` to use `.format()` on `config.export_naming_pattern`.
  2. Pass `config.manifest_author` to the export rendering pipeline.
  3. Disable/hide Save Verification History checkbox.

### Definition of Done
✓ Code builds
✓ Tests pass
✓ Manual verification complete
✓ No architecture changes

---

## SET-004: Settings - Performance Page Fixes
**Priority**: P2
**Estimated Time**: 20 min
**Risk**: Medium
**Dependencies**: None

### Implementation Plan
- **Files**: `app/services/scan_worker.py`, `app/application.py`, `app/ui/views/settings_pages/performance_page.py`
- **Action**:
  1. Inject limits into `ScanWorker` and `SessionCacheService`.
  2. Remove Telemetry from UI.
  3. Add listener to `config.updated` in `application.py` to call `logging.getLogger().setLevel` dynamically based on verbose diagnostics setting.

### Definition of Done
✓ Code builds
✓ Tests pass
✓ Manual verification complete
✓ No architecture changes
