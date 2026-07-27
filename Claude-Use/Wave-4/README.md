# Wave 4 Engineering Summary

## 1. Engineering Summary
Wave 4 targets the remainder of the settings pages and standalone UI components. The goal is to migrate hardcoded integer dimensions to `t.spacing` and `t.sizing` tokens. 
*(Note: `general_page.py` and `performance_page.py` were reviewed and found to already be fully compliant with semantic tokens, so they were excluded from this wave).*

## 2. Files
- `app/ui/views/settings_pages/scan_page.py`
- `app/ui/views/settings_pages/support_page.py`
- `app/ui/views/settings_pages/export_verify_page.py`
- `app/ui/components/toast.py`
- `app/ui/components/algorithm_picker.py`
- `app/ui/views/placeholder_view.py`

## 3. Dependency Graph
- **`scan_page.py`** → Used by `settings_view.py` → `main_window.py`
- **`support_page.py`** → Used by `settings_view.py` → `main_window.py`
- **`export_verify_page.py`** → Used by `settings_view.py` → `main_window.py`
- **`toast.py`** → Standalone overlay (managed by `ToastManager` globally)
- **`algorithm_picker.py`** → Used by `scan_page.py` and `export_panels.py`
- **`placeholder_view.py`** → Used by `main_window.py` and router.

## 4. Implementation Order
1. `toast.py` (Independent component)
2. `algorithm_picker.py` (Component used in settings)
3. `placeholder_view.py` (Independent view)
4. `scan_page.py` (Settings page)
5. `export_verify_page.py` (Settings page)
6. `support_page.py` (Settings page)

## 5. Risk Assessment
- **Low Risk:** `scan_page.py`, `export_verify_page.py`, `placeholder_view.py`. Simple layout spacing updates.
- **Medium Risk:** `support_page.py`, `algorithm_picker.py`, `toast.py`. Multiple nested spacing declarations and `QSize` widget constraints that need exact mapping without breaking structural UI elements (zero-margins).

## 6. Claude-Use package
Generated 6 individual deterministic patch manifests in `Claude-Use/`:
- `wave4_scan_page.md`
- `wave4_support_page.md`
- `wave4_export_verify_page.md`
- `wave4_toast.md`
- `wave4_algorithm_picker.md`
- `wave4_placeholder_view.md`

## 7. Validation Checklist
- [ ] Run `python -m compileall app`
- [ ] Run `python main.py`
- [ ] Instantiate `ScanPage`, `SupportPage`, `ExportVerifyPage` programmatically.
- [ ] Instantiate `ToastManager` and `AlgorithmPicker`.
- [ ] Check for `ImportError` or `NameError` in constructors.
- [ ] Verify `current_theme()` is correctly scoped without syntax errors.
