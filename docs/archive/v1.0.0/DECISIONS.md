# Architecture Decision Records (ADR)

This file tracks the permanent institutional memory of the Pramaan project. Every significant architectural decision shall receive an entry here.

---

## ADR-0001: Use SelectorMode for Advanced Export Dialog

**Status:** Accepted  
**Date:** 2026-07-18  
**Implementation Phase:** Phase 2  

### Context
Phase 2 required creating an "Advanced" layout for the Export screen, offering raw data formats (JSON, TXT, HTML, Manifest) rather than the standard dropdown (PDF, DOCX). The UI needed visual isolation, but the underlying export pipeline (Destination selection, Metadata toggles, Source filtering, Worker execution) was functionally identical.

### Decision
We will inject a `SelectorMode` Enum (`STANDARD`, `ADVANCED`) into the existing `ExportDialog` constructor and branch the `_build_format_section` based on this flag, rather than creating a separate dialog class.

### Alternatives Considered & Rejected
**Alternative A: Create `AdvancedExportDialog`**
- *Reason for Rejection:* Would duplicate 900+ lines of critical dialog orchestration logic, deferred signal binding, validation, and layout logic. Violates the core mandate "Never duplicate dialog logic."

**Alternative B: `FormatSelectorWidget` Composition**
- *Reason for Rejection:* While architecturally elegant, it introduced unnecessary abstraction overhead, additional signal routing, and lifecycle management for a requirement that currently supports only two hardcoded UI modes. 

### Consequences
- **Positive:** Zero duplication of the backend export orchestration logic. Total preservation of existing thread-safety parameters.
- **Negative:** `ExportDialog` acts slightly as a God Object with internal branching, requiring careful scoping (which led to HOTFIX-001/002). 

### Review Date
Next review scheduled for Phase 4 (Architecture Refactoring) if a third mode is ever required.
