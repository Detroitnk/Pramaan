# FolderHash Desktop

Professional Windows desktop application for digital-forensics file integrity.
FolderHash Desktop is the flagship member of the FolderHash family; it is a
**presentation layer** over the zero-dependency FolderHash CLI engine and never
reimplements hashing, scanning, exporting, or verification.

> **Version 1.0 Milestone 6 — Settings & Configuration Complete.**
> The application is feature-complete for v1.0. Core scanning, hashing, duplicate detection, history, exports (CSV, TXT, JSON, HTML, Manifest), verification, and global settings are fully implemented and stable.
> Recent updates include a comprehensive theme modernization (introducing the Honeycomb and Blue Eclipse palettes) alongside a complete official branding migration.

## Architecture

Four layers with strict, one-directional dependencies
(`../.ai-docs/DESKTOP_ARCHITECTURE.md`):

```
Platform  ──▶ UI ──▶ Services ──▶ Engine (bundled folderhash/ CLI package)
```

* **Engine** — the bundled `folderhash/` package (a copy of
  `folderhash-cli/folderhash/`). Imported as a library, exactly like the GUI.
* **Services** — `EventBus`, `ConfigService`, `DesktopScanService`. Wrap the
  engine with background execution, progress events, and cancellation.
* **UI** — PySide6 main window, views, components, dialogs, themes.
* **Platform** — data paths, native dialogs, DPI awareness. No-ops off Windows.

## Framework choice: PySide6 (Qt)

Evaluated against the brief's criteria — professional appearance, native Windows
feel, an excellent table widget, high-DPI support, long-term maintenance,
threading, and packaging. PySide6 wins on every axis:

| Criterion | PySide6 | Dear PyGui | wxPython | CustomTkinter |
|---|---|---|---|---|
| Professional appearance | Excellent (Qt styling/QSS) | Good (game-style) | Dated | Good |
| Native Windows feel | Excellent | Weak | Good | Weak |
| Table widget | `QTableView` + model (virtual, 100K+ rows) | Basic | Grid | None native |
| High-DPI | First-class per-monitor v2 | Partial | Partial | Limited |
| Threading + UI marshaling | `QTimer`/signals/slots | Manual | Manual | Manual |
| Packaging (PyInstaller) | Mature, well-documented | OK | OK | OK |
| Maintenance | Official Qt for Python (LGPL) | Community | Community | Community |

The design system (`../.ai-docs/UI_DESIGN_SYSTEM.md`) maps cleanly onto Qt style
sheets, and `QAbstractTableModel` gives the virtualized results table the brief
requires. PySide6 is therefore the sole UI dependency.

## Running from source

```bash
cd folderhash-desktop
python -m venv .venv
# Windows:  .venv\Scripts\activate
# POSIX:    source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

The bundled engine is preferred automatically; in the mono-repo the sibling
`folderhash-cli/` is used as a fallback.

## Testing

```bash
pip install -r requirements-dev.txt
pytest tests/            # service/model/config tests run headless (no display)
pytest -m "not ui"       # skip tests that require a Qt display
```

## Building a Windows executable

```bash
pip install -r requirements-dev.txt
python build/build.py            # or: pyinstaller build/folderhash-desktop.spec
```

Output lands in `dist/`. Installer scripts live in `installer/` (NSIS + WiX).

## Data locations

| Data | Installed | Portable (`portable.marker` present) |
|---|---|---|
| Config | `%APPDATA%/FolderHash/config.json` | `./data/config.json` |
| Logs | `%APPDATA%/FolderHash/logs/` | `./data/logs/` |
| Temp | `%LOCALAPPDATA%/FolderHash/temp/` | `./data/temp/` |

## License

MIT — Nishant Kumar. The bundled `folderhash/` engine retains its original MIT
license. See `LICENSE`.
