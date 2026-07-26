# FolderHash Desktop Engineering Documentation

## Purpose
This directory contains the finalized engineering specifications and implementation plans for the PRAMAAN / FolderHash Desktop project. These documents are designed for structured execution, ensuring traceability and architectural compliance.

## Folder Structure
- `Problems/v1.2/`: Active version-controlled engineering specifications.

## Document Map
- `00_PROJECT_STATUS.md`: Overall sprint status and priorities.
- `01_UI_IMPLEMENTATION.md`: UI and UX improvements.
- `02_EXPORT_IMPLEMENTATION.md`: Export engine enhancements.
- `03_SETTINGS_IMPLEMENTATION.md`: Settings and configuration adjustments.
- `04_SCAN_IMPLEMENTATION.md`: Scanning engine updates.
- `05_ARCHITECTURE_BLOCKERS.md`: Architectural limitations and blocked items.
- `06_CLAUDE_EXECUTION_ORDER.md`: The strict sequence of execution for Claude Code.
- `07_SECURITY_IMPLEMENTATION.md`: Security specific implementations (SEC-001).
- `08_ARCHITECTURE_DEBT.md`: Register for architectural debt and deferred improvements.

## Issue Categories
- **UI**: User Interface and Experience
- **SCAN**: Scanning Engine
- **SET**: Settings
- **ARCH**: Architecture
- **SEC**: Security

## Execution Workflow
1. Start at `06_CLAUDE_EXECUTION_ORDER.md`.
2. Follow the sequence exactly.
3. Reference the specific document for each implementation step.
4. Complete the Implementation Review Checklist for each issue.
5. Do NOT rewrite the architecture or introduce major refactors.

## Architecture Rules
- **Frozen Architecture**: No major architectural changes are permitted in this sprint.
- **Minimal Diffs**: Keep changes as isolated and minimal as possible.
- **No Unnecessary Refactoring**: Do not rename variables or reorganize files unless explicitly instructed.

## Blocked Items
- **ARCH-001**: Timestamp Architecture Review (Deferred due to frozen `RenderingContext`). See `08_ARCHITECTURE_DEBT.md` (AD-001).

## Current Sprint Status
- **Sprint**: Sprint 4
- **Status**: Ready for Implementation

## Where Claude Should Start
Claude Code should begin by reading `06_CLAUDE_EXECUTION_ORDER.md` to understand the workflow, then proceed to the first issue (UI-001) in `01_UI_IMPLEMENTATION.md`.
