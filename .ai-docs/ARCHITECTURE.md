# Application Architecture
**Version:** 1.1.0

## 1. System Topology
FolderHash Desktop is composed of three distinct logical layers:

1. **CLI/Engine (`folderhash/`)**: The core hashing logic, file traversal, duplicate detection, and verification algorithms. Agnostic to the UI.
2. **Service Layer (`app/services/` & `app/models/`)**: The asynchronous bridge. Mediates between the GUI and the Engine. Wraps blocking I/O calls in threads and marshals results back via Events.
3. **Presentation Layer (`app/ui/`)**: The PySide6 frontend. Entirely dumb; reacts only to `EventBus` signals and user input.

## 2. Core Dependencies
- **PySide6**: Application framework and Qt bindings.
- **Python 3.10+**: Core runtime.
- **folderhash**: Internal CLI package (vendored or installed in virtual environment).

## 3. The EventBus & State Management
- `ConfigService` provides the single source of truth (`DesktopConfig`).
- When settings mutate, `ConfigService` saves to disk and emits `config.updated` via the `EventBus`.
- `MainWindow` listens for `config.updated` and propagates the configuration downward to `ScanView`, `VerifyView`, and the `ThemeManager`.
- **Constraint**: Widgets must never rebuild their primary layout upon receiving an update; they should mutate existing widget state only (e.g., `set_selected()`, `.setStyleSheet()`) to prevent QObject deletion errors.

## 4. UI Layer Architecture
- **ThemeManager**: Ingests CSS tokens and `DesktopConfig` settings (like `ui_density` and `font_size`) to compile dynamic QSS stylesheets on the fly.
- **Navigation**: Managed via a Sidebar driving a `QStackedWidget`.
- **Modals & Dialogs**: Fire-and-forget. Transient overlay windows.

## 5. Performance Architecture (Milestone 7)
*See `PERFORMANCE_ARCHITECTURE.md` for a complete breakdown of the Producer-Consumer thread pool and lazy-loading architecture designed to scale the application to millions of files.*
