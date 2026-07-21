# Developer Setup

This guide helps contributors set up a development environment for FolderHash Desktop.

## Prerequisites

- **Python 3.10+** (3.12 recommended)
- **Git**
- **PySide6** (installed via pip)

## Clone and Set Up

```bash
git clone https://github.com/nishantkr18/FolderHash.git
cd FolderHash/folderhash-desktop
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux
pip install -r requirements-dev.txt
```

The dev requirements include:
- `PySide6` — Qt for Python UI framework
- `pytest` + `pytest-cov` — testing
- `pyinstaller` — packaging
- `ruff` — linting
- `mypy` — type checking

## Running the Application

```bash
python main.py
```

The entry point (`main.py`) automatically resolves the bundled `folderhash/` engine or falls back to the sibling `folderhash-cli/` directory in the mono-repo.

## Running Tests

```bash
# All tests
pytest tests/ -v

# Headless only (no Qt display required)
pytest tests/ -m "not ui" -v

# With coverage
pytest tests/ --cov=app --cov-report=term-missing
```

## Linting

```bash
ruff check app/ tests/ main.py
ruff format --check app/ tests/ main.py
```

## Type Checking

```bash
mypy app/ main.py
```

## Project Structure

```
folderhash-desktop/
├── main.py              # Entry point
├── app/                 # Desktop application package
│   ├── application.py   # Application lifecycle
│   ├── config.py        # Configuration model
│   ├── constants.py     # App-wide constants
│   ├── models/          # Data models
│   ├── services/        # Business logic (EventBus, ScanService, ConfigService)
│   ├── platform/        # OS-specific integration
│   ├── ui/              # PySide6 UI layer
│   │   ├── components/  # Reusable widgets
│   │   ├── dialogs/     # Modal dialogs
│   │   ├── themes/      # Theme tokens and manager
│   │   └── views/       # Feature views
│   └── utils/           # Cross-cutting helpers
├── folderhash/          # Bundled CLI engine (DO NOT MODIFY)
├── assets/              # Icons, splash, branding
├── build/               # PyInstaller spec and hooks
├── installer/           # NSIS and WiX scripts
├── tests/               # Test suite
└── docs/                # User and developer documentation
```

## Key Rules

1. **Never modify `folderhash/`** — it is a vendored copy of the CLI engine.
2. **Layer dependencies are one-directional**: Platform → UI → Services → Engine.
3. **No `print()` in application code** — use `logging.getLogger(__name__)`.
4. **All long-running work on background threads** — the UI thread never blocks.
5. **Events cross thread boundaries via the EventBus** — never touch widgets from a worker thread.

## Building a Release

See [build-instructions.md](build-instructions.md).
