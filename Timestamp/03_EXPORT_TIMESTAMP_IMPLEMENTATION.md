# Phase 4: Export Timestamp Implementation
**CASE B - Requires Approval**

## Objective
Replace scattered inline `datetime.now()` calls in the basic exporters (JSON, HTML, Manifest).
*Note: PDF/DOCX are explicitly excluded from this phase because they require RenderingContext modifications (See Phase 5).*

## Architectural Constraint
Currently, `json_exporter.py`, `html_exporter.py`, and `manifest.py` do **not** receive a canonical `generated_at_iso` payload string in their `export()` or `generate()` signatures. This forces them to generate timestamps inline. 
To fix this, we must alter the public signatures of these core CLI exporters.

## Required Approval
**Project Owner / Principal Architect**: Do we have explicit approval to modify the function signatures of `json_exporter.py`, `html_exporter.py`, and `manifest.py` to accept `generated_at_iso: str | None = None`?

- [ ] Approved
- [ ] Rejected

*(Claude Code: Do not proceed with this phase unless the checkbox above is marked 'Approved')*

## Expected Diff
- **Files**: 3 (`json_exporter.py`, `html_exporter.py`, `manifest.py`) + Callers in `export_service.py`.
- **LOC**: ~20
- **Tests**: 0
- **Risk**: Medium
- **Dependencies**: Phase 1

## Implementation (If Approved)

### 1. Function Signatures
Update the signature in the respective exporters to include `generated_at_iso: str | None = None`. 
Update the callers in `export_service.py` to pass the canonical timestamp (e.g. from `ReportDataMapper`).

### 2. File: `folderhash/exporters/json_exporter.py`
- **Replace**: `datetime.now(timezone.utc).isoformat()`
- **With**: `generated_at_iso or app.utils.time_utils.now_utc()`

### 3. File: `folderhash/exporters/html_exporter.py`
- **Replace**: `now = datetime.now(timezone.utc).strftime(...)`
- **With**: `now = app.utils.time_utils.format_display_datetime(generated_at_iso or app.utils.time_utils.now_utc())`

### 4. File: `folderhash/manifest.py`
- **Replace**: `datetime.now(timezone.utc).isoformat()`
- **With**: `generated_at_iso or app.utils.time_utils.now_utc()`

## Verification
- Run a JSON, HTML, and Manifest export.
- Verify the exported timestamps perfectly match the requested Canonical Timestamp.

## Rollback
- Revert signature changes and caller updates.

## Definition of Done
- Exporters consume the passed canonical timestamp instead of generating runtime values.
