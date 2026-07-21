# Testing Guide
**Version:** 1.0.0

## 1. Unit Testing Strategy
- Tests should mock all `Service` layer dependencies.
- Use `pytest` for all unit logic.
- Target > 80% coverage on core `folderhash/` CLI engine logic.
- Ensure all custom Qt Widgets (e.g., `DataTable`, `ProgressPanel`) are tested independently by simulating signals.

## 2. Integration Testing
- Test the full pathway: `ConfigService` -> `EventBus` -> `MainWindow` -> `Views`.
- *Wait/Yield:* Qt event loops must be manually pumped in tests via `QTest.qWait()` or `app.processEvents()` to allow signals to settle before assertions.

## 3. Regression Testing Framework
Whenever a bug is fixed (e.g., the Milestone 6 Widget Lifecycle Regression), a regression test MUST be added:
- Ensure `MainWindow.update_config()` successfully returns without throwing `AttributeError`.
- Ensure widgets maintain focus/state after dynamic theme swaps.
- Ensure finite state machine teardowns (e.g., `CompletionHub` animations) cleanly detach signal callbacks and dereference memory states upon widget hide.

## 4. Performance & Benchmark Testing (Milestone 7)
*See `PERFORMANCE_TEST_PLAN.md` for specific criteria regarding load tests, stress tests, memory profiling, and UI responsiveness.*

## 5. UI Automation
- **PySide6/QTest**: Used for simulating mouse clicks and verifying layout states.
- **Rules**: Never rely on hardcoded sleep times. Always wait for specific signals or UI state changes.
