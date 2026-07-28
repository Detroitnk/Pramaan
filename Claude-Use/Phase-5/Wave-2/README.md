# Phase 5 — Wave 2: Static Analysis & Code Quality Hardening (UI Views)

## Wave Objective
The objective of Wave 2 in Phase 5 is to address technical debt identified by static analysis tools (`flake8`) within the primary UI views. By eliminating unused imports (F401) and unused local variables (F841), we reduce the application's memory footprint, improve module load times, and eliminate namespace shadowing. 

## Scope
* Removal of unused F401 imports across `app/ui/views/` and its subpackages.
* Removal of unused F841 local variables within the same scope.
* Target files:
  - `dashboard_view.py`
  - `export_view.py`
  - `scan_view.py`
  - `verify_view.py`
  - `settings_view.py`
  - `settings_pages/*.py`

## Non-Goals
* Refactoring active logic.
* Fixing static analysis warnings outside of the `app/ui/views` directory.
* Renaming active variables or restructuring imports that are currently in use.
* Modifying business logic or engine integration.

## Success Criteria
* Running `flake8` against `app/ui/views/` yields zero F401 or F841 warnings.
* The application launches and functions identically to Wave 1.
* No `NameError` or `ImportError` exceptions at runtime.

## Deliverables
* Cleaned import blocks in the specified UI views.
* Removed unused variable assignments.
* Validation demonstrating a clean static analysis pass.

## Risks
* **NameErrors:** Over-zealous deletion might remove an import that is actually used dynamically or via `eval()`/`locals()`, though static analysis usually flags these correctly.
* **Merge Conflicts:** If other concurrent work modifies these import blocks.

## Exit Criteria
* All items in `validation.md` pass successfully.
* The specific files modified have 0 flake8 warnings.
