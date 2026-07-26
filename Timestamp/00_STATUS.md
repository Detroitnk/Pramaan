# Global Timestamp Migration Status

## Product Owner Question
**Display Policy**: For a forensic engine, storage in UTC is correct (canonical). However, for the desktop application's UI, there is a legitimate tradeoff. Displaying local time (with a clear timezone label) is common because it matches what investigators see on their workstation. 

We need an explicit product decision on the UI Display Policy:
- [ ] Option 1: Always UTC with explicit labels (e.g., `2026-07-20 14:30:00 UTC`).
- [ ] Option 2: Configurable / System Local Time with explicit labels (e.g., `2026-07-20 20:00:00 IST`).

*Please answer this before Claude Code begins Phase 2.*

## Migration Phases
This implementation must be executed exactly in this order. Do not skip phases. Do not mix phases.

1. **Phase 1: Time Utilities** (`01_TIME_UTIL_IMPLEMENTATION.md`) - Safe (CASE A)
2. **Phase 2: UI Formatting** (`02_UI_TIME_STANDARDIZATION.md`) - Safe (CASE A)
3. **Phase 3: Filename Generation** (`04_FILENAME_STANDARDIZATION.md`) - Safe (CASE A)
4. **Phase 4: Exporters** (`03_EXPORT_TIMESTAMP_IMPLEMENTATION.md`) - Blocked (CASE B)
5. **Phase 5: Architecture Blocker** (`05_ARCHITECTURE_BLOCKER.md`) - Blocked (CASE B)

Load the corresponding markdown document for each phase. Do not invent requirements outside of these documents.
