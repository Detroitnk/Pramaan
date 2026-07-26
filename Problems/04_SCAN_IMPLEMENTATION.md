# Scan Implementation Specifications

Version: 1.2
Last Updated: 2026-07-19
Sprint: Sprint 4
Status: Ready for Implementation
Prepared By: Gemini Analysis
Consumer: Claude Code
Architecture: Frozen

## SCAN-001: Single File Scan Support
**Priority**: P0
**Estimated Time**: 45 min
**Risk**: Medium
**Dependencies**: None

### Verified Facts
- Strict folder-only scanning. `InvalidTargetError` on files.
- `FolderScanner` strictly asserts `is_dir()`.

### Recommendations
- Seamlessly handle either single file or folder.

### Implementation Plan
- **Files**: `app/ui/views/scan_view.py`, `app/services/scan_worker.py`, `app/ui/components/sidebar.py`
- **Action**:
  - `scan_worker.py`: Intercept single file target. Yield single `FileRecord` directly instead of instantiating `FolderScanner`.
  - `scan_view.py`: Bifurcate "Browse" button into "Browse Folder" and "Browse File" (using `getOpenFileName`).
  - `sidebar.py` (Security Patch): In `_open_folder(folder_path)`, if `p.is_file()`, use `p = p.parent` before calling `os.startfile` to prevent payload execution.

### Known Unknowns
- Internal pipeline may depend strictly on directory root strings. If so, graceful degradation is needed. If encountered: STOP.

### Definition of Done
✓ Code builds
✓ Tests pass
✓ Single file scanning succeeds
✓ Sidebar payload execution vulnerability patched
✓ Manual verification complete
✓ No architecture changes
