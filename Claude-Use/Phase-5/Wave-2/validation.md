# Phase 5 Wave 2 Validation Checklist

This checklist must be executed completely after all Wave 2 implementation is finalized to ensure no imports that were actually in use were mistakenly deleted.

## 1. Compile & Lint
- [ ] Run `python -m compileall app`. Verify that all Python files successfully compile to bytecode without syntax or import failures.
- [ ] Run `python -m flake8 app/ui/views/`. Verify the output is completely empty (no F401 or F841 warnings).
- [ ] Run `pytest tests/`. Verify 100% of existing tests pass.

## 2. Runtime Smoke Test
- [ ] Launch application: `python main.py`.
- [ ] Verify application starts without `ImportError` or `NameError` exceptions in the console.
- [ ] Navigate to every main view via the sidebar (Dashboard, Scan, Verify, Settings, etc.).
- [ ] In the Scan view, click the "Select Directory" and "Start Scan" buttons to ensure all UI callbacks function normally without `NameError`.
- [ ] In the Verify view, attempt to load a manifest.
- [ ] In the Settings view, click through every single settings page (General, Performance, Scan, Export/Verify, Support).
- [ ] Trigger an error (e.g., attempt to verify with no manifest selected) and ensure error dialogs render without `NameError`.

## 3. UI Integrity
- [ ] Confirm no fonts shifted to system defaults (ensuring the removal of `QFont`/`QFontMetrics` did not break typography).
- [ ] Confirm no layouts collapsed or expanded incorrectly (ensuring the removal of `QSizePolicy` did not break spacing).

## 4. Packaging
- [ ] Run the PyInstaller build script: `build.bat` (or equivalent).
- [ ] Verify PyInstaller completes successfully without missing module warnings for `app.ui.views`.

## 5. Regression
- [ ] Complete one end-to-end scan.
- [ ] Complete one end-to-end verify.
- [ ] Complete one export (JSON).
