# Production Regression Checklist

*Status: PASS / FAIL / NOT TESTED*

## Core UI
- [ ] Main Window initialization: NOT TESTED
- [ ] Navigation sidebar: NOT TESTED
- [ ] Status bar updates: NOT TESTED

## Services
- [ ] Scanning Engine (Hashing, traversing): NOT TESTED
- [ ] Verification Engine (Integrity checks): NOT TESTED
- [ ] Export Service (CSV/JSON generation): NOT TESTED
- [ ] History Service (SQLite storage/retrieval): NOT TESTED
- [ ] Session Cache Service: NOT TESTED
- [ ] Diagnostics Tracker: NOT TESTED
- [ ] Update System (Check for updates): NOT TESTED

## Theming & Accessibility
- [ ] Theme Manager (Global QSS application): NOT TESTED
- [ ] Live Theme Switching: NOT TESTED
- [ ] Keyboard Tab navigation: NOT TESTED
- [ ] Screen reader annotations: NOT TESTED

## Application Lifecycle
- [ ] Application Startup: NOT TESTED
- [ ] Graceful Application Exit: NOT TESTED
- [ ] Background thread cleanup: NOT TESTED
- [ ] Crash handling / Error catching: NOT TESTED

## System & OS
- [ ] File Permission handling: NOT TESTED
- [ ] Logging (File writes, log rotation): NOT TESTED
- [ ] Memory limits under heavy load: NOT TESTED

## Build & Distribution
- [ ] Build System (`build.bat`): NOT TESTED
- [ ] Installer Generation: NOT TESTED
- [ ] Portable Build Execution: NOT TESTED
