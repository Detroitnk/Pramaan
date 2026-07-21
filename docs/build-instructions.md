# Build Instructions

## Prerequisites

- Python 3.10+ with pip
- Development dependencies installed: `pip install -r requirements-dev.txt`
- For installers: [NSIS 3.x](https://nsis.sourceforge.io/) (optional)

## Quick Build

```bash
# Windows
build.bat              # Build executable
build.bat all          # Build everything
build.bat clean        # Clean artifacts

# Cross-platform
python build/build.py --target exe
python build/build.py --target all
python clean.py
```

## Build Targets

### Executable Bundle (`exe`)

```bash
python build/build.py --target exe
```

Runs PyInstaller against `build/folderhash-desktop.spec`, producing a single-directory bundle in `dist/FolderHash/`. The bundle includes:

- `FolderHash.exe` — the application executable (console-free)
- `folderhash/` — the bundled CLI engine
- `assets/` — icons, splash screen, branding
- `docs/` — user documentation
- `LICENSE` — MIT license
- Qt runtime libraries and plugins

Post-build validation automatically checks that the executable, assets, and engine are present.

### Release Layout (`release`)

```bash
python build/build.py --target release
```

Creates a release-ready directory in `dist/release/FolderHash/` with documentation and license files copied alongside the bundle.

### Portable Archive (`portable`)

```bash
python build/build.py --target portable
```

Adds a `portable.marker` file to the bundle and creates `dist/FolderHash-portable.zip`. When the marker is present, all application data is stored in `./data/` beside the executable instead of `%APPDATA%`.

### NSIS Installer (`installer`)

```bash
python build/build.py --target installer
```

If NSIS is installed and on PATH, this builds `dist/FolderHash-setup.exe`. The installer provides:

- Installation directory selection
- Desktop and Start Menu shortcuts
- Uninstaller with Add/Remove Programs registration
- MIT license display

To build manually:

```bash
cd installer
makensis folderhash.nsi
```

### All Targets (`all`)

```bash
python build/build.py --target all
```

Builds the executable, release layout, portable archive, and installer (if NSIS is available).

## Cleaning

```bash
python clean.py
```

Removes `dist/`, `build/output/`, `__pycache__/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, `htmlcov/`, `.coverage`, and compiled Python files.

## PyInstaller Spec Details

The spec file (`build/folderhash-desktop.spec`) configures:

- **Entry point:** `main.py`
- **Mode:** Single-directory (`--onedir`) for debuggability
- **Bundled data:** `folderhash/`, `assets/`, `docs/`, `LICENSE`
- **Hidden imports:** `PySide6.QtSvg`, `PySide6.QtSvgWidgets`, plus the engine submodules via `build/hooks/hook-folderhash.py`
- **Excluded:** `tkinter`, `matplotlib`, `numpy`, `PIL`
- **Console:** Disabled (GUI application)
- **Icon:** `build/icon.ico`
- **Version info:** `build/version_info.txt` (Windows VERSIONINFO resource)

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError: folderhash` | Ensure `folderhash/` directory exists at the project root |
| Missing Qt plugins | Check that `PySide6.QtSvg` is in hidden imports |
| Antivirus blocks exe | Sign the executable or add an exclusion |
| NSIS not found | Install NSIS and add to PATH |
