# Phase 5: Architecture Blocker (RenderingContext)
**CASE B - Requires Approval**

## Objective
The PDF and DOCX renderers currently regenerate timestamps at runtime because `RenderingContext` is frozen and does not carry `generated_at_iso`. This causes forensic temporal drift.

## Architectural Constraint
Modifying `RenderingContext` requires lifting the "Frozen Architecture" restriction for this specific interface.

## Required Approval
**Project Owner / Principal Architect**: Do we have explicit approval to modify the `RenderingContext` dataclass signature to include `generated_at_iso`?

- [ ] Approved
- [ ] Rejected

*(Claude Code: Do not proceed with this phase unless the checkbox above is marked 'Approved')*

## Expected Diff
- **Files**: 3 (`pagination.py`, `design.py`, `report_renderer.py`)
- **LOC**: ~10
- **Tests**: 0
- **Risk**: Medium
- **Dependencies**: Phase 1

## Proposed Implementation (If Approved)

### 1. File: `app/services/export/layout/pagination.py`
- **Class**: `RenderingContext`
- **Action**: Add field.
```python
    generated_at_iso: str | None = None
```

### 2. File: `app/services/export/design.py`
- **Function**: `footer_text()`
- **Action**: Modify to format the provided timestamp precisely (using `time_utils.format_display_datetime`), avoiding `datetime.now()`.

### 3. File: `app/services/report_renderer.py`
- **Function**: (Instantiations of `RenderingContext`)
- **Action**: Pass `data.generated_at_iso` into `RenderingContext` when calling the LayoutEngine.

## Verification
- Export a PDF and DOCX.
- Verify the footer timestamp explicitly matches the canonical timestamp defined in the exported report metadata (Zero temporal drift).

## Rollback
- Revert `RenderingContext`, `design.py`, and `report_renderer.py`.

## Definition of Done
- PDF/DOCX exporters no longer generate runtime timestamps.
