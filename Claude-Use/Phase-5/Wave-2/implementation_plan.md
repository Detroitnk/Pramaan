# Implementation Plan: Phase 5 Wave 2

This roadmap details the sequential mechanical passes for Wave 2: Static Analysis Hardening (UI Views). Claude must strictly adhere to these passes without engaging in opportunistic refactoring.

## Pass 1: Dashboard & Export Views (Imports)
* **Objective:** Clean up unused imports in `dashboard_view.py` and `export_view.py`.
* **Target Files:**
  - `app/ui/views/dashboard_view.py`
  - `app/ui/views/export_view.py`
* **Actions:** Execute `Manifest-1.md`.

## Pass 2: Scan & Verify Views (Imports)
* **Objective:** Clean up unused imports in `scan_view.py` and `verify_view.py`.
* **Target Files:**
  - `app/ui/views/scan_view.py`
  - `app/ui/views/verify_view.py`
* **Actions:** Execute `Manifest-2.md`.

## Pass 3: Settings Views & Sub-pages (Imports)
* **Objective:** Clean up unused imports in the `settings_view.py` coordinator and its sub-pages.
* **Target Files:**
  - `app/ui/views/settings_view.py`
  - `app/ui/views/settings_pages/general_page.py`
  - `app/ui/views/settings_pages/export_verify_page.py`
  - `app/ui/views/settings_pages/performance_page.py`
  - `app/ui/views/settings_pages/scan_page.py`
  - `app/ui/views/settings_pages/support_page.py`
* **Actions:** Execute `Manifest-3.md`.

## Pass 4: Unused Local Variables (Dashboard & Verify)
* **Objective:** Clean up unused local variables (F841) isolated from the import cleanup to reduce reasoning overhead.
* **Target Files:**
  - `app/ui/views/dashboard_view.py`
  - `app/ui/views/verify_view.py`
* **Actions:** Execute `Manifest-4.md`.

## Pass 5: Validation
* **Objective:** Confirm flake8 compliance without regressions.
* **Actions:** Execute the steps in `validation.md` to ensure zero F401/F841 warnings remain in the target files.
