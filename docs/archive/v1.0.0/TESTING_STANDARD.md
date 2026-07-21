# Testing Standard

**Version:** 1.0  
**Project:** Pramaan (FolderHash Desktop)

To comply with the Zero Regression Policy, the following testing matrices must be strictly adhered to before any code merges.

## 1. Static Analysis
- **Scoping Validation:** Ensure enums, inner classes, and default arguments resolve correctly at definition time.
- **Dependency Injection Check:** UI Views must not manually instantiate services.
- **Import Linting:** Prevent circular dependencies.

## 2. Runtime Tests
- Unit testing of isolated logic (e.g., pure math, string formatters).
- Model serialization and deserialization parsing.

## 3. Smoke Tests
Must be manually or automatically executed before passing the Stability Gate:
1. Application Launch
2. Complete Directory Scan
3. Generate Export (Primary)
4. Generate Export (Advanced)
5. Theme Toggle
6. Graceful Shutdown

## 4. Performance Tests
Must satisfy the Constitutional Performance Budgets:
- Startup: `< 2.0s`
- Dialog Render: `< 100ms`
- Theme Switch: `< 50ms`

## 5. Security Validation
Mandatory before moving from Beta to Release Candidate:
- **Dependency Audit:** No vulnerable third-party packages.
- **Path Traversal Review:** Verify no unsanitized user input modifies export paths.
- **Export Integrity:** Verify the hash output exactly matches the mathematical baseline.

## 6. Persistence & Memory Validation
- Validate atomic JSON writes (simulate sudden process kill).
- Verify background `QRunnable` threads terminate cleanly.
- Verify `QDialog` instances are garbage collected upon close.

## 7. Accessibility (a11y)
- Tab order must be strictly defined (Top to bottom, left to right).
- High contrast requirements met.
- Keyboard-only navigation must allow full export execution.
