# PYINSTALLER_PACKAGING.md

## Purpose
This document defines the packaging rules for the PRAMAAN Desktop application.

The executable produced by PyInstaller must behave identically to running the application with:
```bash
python main.py
```
No runtime behavior should differ between source execution and the packaged executable.

## Dynamic Import Rule
The Migration Framework performs dynamic discovery of migration scripts.

It intentionally uses:
- `importlib.import_module()`
- `pkgutil.iter_modules()`

instead of static imports.

**Example:**
```python
importlib.import_module("app.migrations.scripts")
```

PyInstaller performs static dependency analysis and cannot detect dynamically imported modules.

Therefore, the following line in `folderhash-desktop.spec` is mandatory:
```python
collect_submodules("app.migrations.scripts")
```

Removing this line will produce an executable that crashes during startup with:
```text
ModuleNotFoundError: app.migrations.scripts
```

## Dynamic Packages
These packages are loaded dynamically and must always be reviewed when changing the `.spec` file.

**Current list:**
- `app.migrations.scripts`

Whenever another dynamically discovered package is introduced, update the spec immediately.

## Resources That Must Be Bundled
The following resources are runtime assets and must always be included.
- `assets/`
- `docs/`
- `folderhash/`
- `LICENSE`
- `app/resources/`

If new runtime resource folders are introduced, they must also be added to the spec.

## Packaging Checklist
Before every release verify:
- [x] Application starts
- [x] Migration Framework loads
- [x] Registry discovers scripts
- [x] Export engine works
- [x] Themes load
- [x] Icons load
- [x] Reports generate
- [x] Verify Center works

## Future Rule
Whenever code introduces:
- `importlib`
- `pkgutil`
- plugins
- dynamic loading
- reflection

The PyInstaller spec **MUST** be reviewed.

Never assume PyInstaller will automatically include dynamically imported modules.

## AI Documentation Rule
Whenever the `.spec` file changes, this document must be reviewed.

If packaging behavior changes, update this document before closing the task.
