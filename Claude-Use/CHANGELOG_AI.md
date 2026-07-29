# PRAMAAN AI Engineering Log

## Phase 4: Design System Migration

**Implemented**
- ThemeManager and global QSS architecture.
- Centralized semantic tokens (`Sizing`, `Colors`, `Spacing`).
- Applied tokens systematically across all UI dialogs, panels, and cards.
- Restructured Fluent-inspired styling using Python `from __future__ import annotations`.

**Regression**
- None found during initial smoke tests.
- Minor latency identified in `make_pixmap` on full theme reloads.

**Compile**
PASS

**Runtime**
PASS

**Lessons**
- Overusing inline `setStyleSheet` circumvents the ThemeManager. Future elements must stick strictly to layout constraints and global QSS class targeting.
- Qt side-effects from importing modules mean `pyflakes` unused-import warnings should only be acted on when mechanically guaranteed (e.g., local shadowing).

## Phase 4.5: Release Validation & Cleanup Complete

**Pending Implementation**
- Purge hardcoded geometries (48, 24) in favor of semantic `icon_xxl` and `icon_xl`.
- Eliminate local shadowed imports in `export_dialog.py` and `export_panels.py` to achieve zero static-analysis warnings.

## Phase 5: Production Polish & Performance (v2.0.0)


**Implemented**
- Accessibility & UX Polish: Eliminated hardcoded geometries, enforced semantic tokens (`icon_xxl`).
- Static Analysis & Code Quality: Resolved shadowed imports, eliminated static warnings across core UI modules.
- Runtime Performance Optimization: Implemented progress event throttling to prevent UI starvation, added formatter fastpaths.

**Regression**
- Fixed engine progress throttling bug impacting automated tests by migrating throttling to the UI `ProgressPanel` layer.
- Fixed `pikepdf` locking bug on Windows during manifest embedding by buffering PDF rendering entirely in-memory using `io.BytesIO`.

**Compile**
PASS

**Runtime**
PASS (387/387 Tests Passed)

**Lessons**
- Unique replacement rules in AI manifests are essential to prevent drift and ambiguity during implementation.
- UI throttling must be strictly decoupled from Engine-level callbacks. Moving the throttling logic to the `ProgressPanel` ensures downstream programmatic consumers receive 100% of events without drowning the PySide event loop.
- `pikepdf` atomic overwrite functions (`allow_overwriting_input`) on Windows can lead to `PermissionError: [WinError 5]` and file corruption if the upstream dependency (e.g. `reportlab`) uses locking. In-memory `BytesIO` rendering is the cleanest production-grade defense.
- **Versioning Architecture:** Hardcoding versions (e.g. `"1.1.0"`) as fallbacks in constants creates split-brain scenarios and masks version synchronization issues. `pyproject.toml` is the absolute Single Source of Truth (SSOT). Using standard library `tomllib` allows runtime code and build scripts (`build.py`) to safely reference the exact same version string without creating circular dependencies. Tests must assert architecture (Category 1) by reading the SSOT independently to mathematically prove the implementation.

**Phase 5 Status:** Release Ready
**Phase 6 Status:** Ready to Begin
