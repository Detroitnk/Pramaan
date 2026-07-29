# PRAMAAN Repository Snapshot

*Updated post Phase 5*

**Current Branch**: main
**Current Version**: 2.0.0

**Completed Phases**:
- Phase 1: Core Infrastructure
- Phase 2: Engine Integration
- Phase 3: Primary UI Assembly (Waves A-C)
- Phase 4: Design System Migration (Waves 1-6)
- Phase 4.5: Release Validation & QA
- Phase 5: Production Hardening & Optimization

**Active Phase**: Phase 6 (Ready to Begin)

**Pending Phases**:
- Phase 7

**Build Pipeline**:
- Uses PyInstaller
- Entrypoint: `main.py`
- Build script: `build.bat`

**Important Folders**:
- `app/ui/` - All UI layer logic and components
- `app/ui/themes/` - The SSOT for the Design System tokens
- `folderhash/` - Core hashing engine
- `tests/` - pytest suite

**Theme Architecture**:
- Themes are applied globally at runtime via QSS (`ThemeManager`).
- Theme tokens (`Sizing`, `Spacing`, `Colors`, `Radius`) are the Single Source of Truth (SSOT).
- **CRITICAL**: The application supports LIVE THEME SWITCHING. `theme_manager.apply()` is hooked directly into the event bus for config changes.

**Current Technical Debt**:
- `make_pixmap` caching forces UI desynchronization on live theme switches (requires observer pattern).
- Shadowed local imports and unresolved type hint NameErrors masked by `__future__ import annotations`.

**Known Regressions**:
- None identified that block compilation or basic runtime smoke tests.
