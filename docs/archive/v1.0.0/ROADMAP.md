# Project Roadmap

**Version:** 1.0  
**Project:** Pramaan (FolderHash Desktop)

## 1. Completed Phases
- **Phase 0:** Dependency Mapping & Architectural Verification.
- **Phase 1:** Primary Export Cards (PDF, DOCX, CSV). Keyboard accessibility & debouncing.
- **Phase 2:** Advanced Export Dialog. Implementation of Architecture B+ (SelectorMode).

## 2. Current Phase
- **Phase 3:** Recent Export History. Implementation of history list UI fetching from `ExportHistoryService`.

## 3. Deferred Features
Features explicitly delayed to prevent architectural coupling or regression risk:
- "Export Again" action (Deferred pending SessionCacheService injection).
- "Remove From History" action (Deferred pending persistence tier updates).
- Displaying "Hash Algorithm" in history (Deferred pending Model updates).

## 4. Upcoming Phases
- **Phase 4:** Core Architecture Refactoring (Addressing deferred Phase 3 features).
- **Phase 5:** Evidence Package Generation.
- **Phase 6:** XML & SQLite integrations.

## 5. Release Milestones & Long-Term Roadmap
- **v1.1.0 (Current Sprint):** Stabilize export formats and recent history viewing.
- **v1.2.0 (Next Sprint):** Advanced reporting telemetry and robust history management.
- **v2.0.0 (Future):** Complete plugin architecture for dynamic format ingestion.
