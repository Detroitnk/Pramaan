# Claude Execution Order

Version: 1.2
Last Updated: 2026-07-19
Sprint: Sprint 4
Status: Ready for Implementation
Prepared By: Gemini Analysis
Consumer: Claude Code
Architecture: Frozen

## Workflow Instructions
Claude Code should execute the implementation in the exact order specified below. Load only the relevant markdown document from the `Problems/` directory for each step to minimize context usage.

## Global Forbidden Actions
Do NOT:
- Refactor
- Rename variables
- Move files
- Reformat unrelated code
- Change imports unnecessarily
- Upgrade dependencies
- Introduce helper classes
- Rewrite architecture
- Optimize unrelated logic

## Execution Sequence

1. **UI-001** (Dialog Centering)
   - Specs: `01_UI_IMPLEMENTATION.md`
   - Estimated Time: 15 min

2. **UI-002** (Menu Architecture)
   - Specs: `01_UI_IMPLEMENTATION.md`
   - Estimated Time: 10 min

3. **UI-007** (Export Center - Source Panel Adaptive Sizing)
   - Specs: `02_EXPORT_IMPLEMENTATION.md`
   - Estimated Time: 20 min

4. **UI-008** (Export Center - Destination Selector)
   - Specs: `02_EXPORT_IMPLEMENTATION.md`
   - Depends on: Export Dialog base
   - Estimated Time: 30 min

5. **SCAN-001** (Single File Scan Support)
   - Specs: `04_SCAN_IMPLEMENTATION.md`
   - Estimated Time: 45 min

6. **SET-001** (Settings - General Page Fixes)
   - Specs: `03_SETTINGS_IMPLEMENTATION.md`
   - Estimated Time: 15 min

7. **SET-002** (Settings - Scan Config Fixes)
   - Specs: `03_SETTINGS_IMPLEMENTATION.md`
   - Estimated Time: 15 min

8. **SET-003** (Settings - Export Verify Page Fixes)
   - Specs: `03_SETTINGS_IMPLEMENTATION.md`
   - Depends on: Export Pipeline
   - Estimated Time: 20 min

9. **SET-004** (Settings - Performance Page Fixes)
   - Specs: `03_SETTINGS_IMPLEMENTATION.md`
   - Estimated Time: 20 min

10. **UI-003, UI-004, UI-005, UI-006** (Duplicate Page UX/UI Fixes)
    - Specs: `01_UI_IMPLEMENTATION.md`
    - Estimated Time: 40 min

11. **ARCH-001** (Timestamp Architecture Review)
    - **Status: BLOCKED**
    - Specs: `05_ARCHITECTURE_BLOCKERS.md`
    - Action: Skip (Do not implement)

## Definition of Done (Per Issue)
✓ Code builds
✓ Tests pass
✓ Manual verification complete
✓ No architecture changes
✓ No new dependencies
✓ Public APIs unchanged
✓ Documentation updated (if needed)
