# Phase 5 — Wave 3 Dependencies & Execution Order

## Execution Constraints
These manifests MUST be executed strictly in sequential order.
Each manifest targets a completely isolated component of the UI/Services layer to prevent merge conflicts or cross-contamination.

## Dependency Graph
```mermaid
graph TD
    M2[Manifest 2: Table Recycling]
    M3[Manifest 3: Progress Throttling]
    M4[Manifest 4: Formatter Fastpaths]
    
    M2 --> M3
    M3 --> M4
```

## Rollback Plan
Since these changes do not touch the database schemas or persistent disk layouts, rolling back is simply a `git checkout` of the affected file.

*   Manifest 2 -> `git checkout app/ui/views/dashboard_view.py`
*   Manifest 3 -> `git checkout app/services/scan_worker.py app/services/verification_worker.py`
*   Manifest 4 -> `git checkout app/utils/formatters.py`
