# ADR-0002 — Export Engine Pipeline Architecture

## Status
Accepted

## Context
During the migration of the legacy Export Engine to V2, we needed to integrate flat-file formats (CSV, TXT, JSON, HTML) into the new architecture. 

The original V2 engine unconditionally executed `LayoutEngine` and `PaginationEngine` to compute physical `PageBlock` elements for PDF and DOCX formats. However, running pagination algorithms on millions of raw records for a CSV export is fundamentally broken—it introduces severe mathematical and performance overhead for data that has no physical layout. 

We needed a way to execute layout and pagination **only** for visual documents (PDF, DOCX) while directly streaming `ReportData` to data formats (CSV, JSON, TXT).

## Options Considered

1. **Conditional Checks (Hardcoded)**
   * The Engine checks `if format in ("pdf", "docx")`.
   * *Rejected*: Brittle, non-extensible, and couples the Engine to specific renderer identities.

2. **Capability Flags (`REQUIRES_LAYOUT=True`)**
   * Renderers declare boolean capabilities. The Engine checks these to build dynamic execution paths.
   * *Rejected*: Leads to orchestration drift. As more formats (REST, Cloud, Excel) are added, the Engine devolves into "boolean flag soup" trying to account for combinations of capabilities, explicitly violating the Open/Closed Principle.

3. **Pipeline Strategy Objects**
   * The entire engine receives a `PipelineStrategy` which handles its own execution.
   * *Rejected*: While highly OCP-compliant, it introduces unnecessary abstraction, factories, and dependency injection overhead for an engine that currently only has two execution paths.

## Decision
We chose **Pipeline Descriptors**.

We introduce a `PipelineType` enum (`DOCUMENT`, `DATA`). Every renderer declares its required pipeline (`pipeline_type = PipelineType.DOCUMENT`).

The `ExportService` Engine orchestrator acts as a Dispatcher:
```python
if renderer.pipeline_type == PipelineType.DOCUMENT:
    return self._execute_document_pipeline(...)
elif renderer.pipeline_type == PipelineType.DATA:
    return self._execute_data_pipeline(...)
```

## Rationale
This approach strikes the perfect balance of simplicity, extensibility, and maintainability.
- **Open/Closed Principle (OCP)**: The Engine never accumulates format-specific logic. New renderers simply map themselves to an existing cohesive pipeline.
- **Interface Segregation Principle (ISP)**: Data renderers no longer receive `pages` or `context`, which they do not understand or use.
- **DRY**: Layout and Pagination logic remain perfectly centralized in the Engine, avoiding duplicated orchestration inside individual renderers.

## Migration Impact
1. `BaseReportRenderer` requires a `pipeline_type` property.
2. `ExportService` splits into two execution paths.
3. Legacy flat-file exporters can now safely be migrated without triggering fatal performance regressions in the `PaginationEngine`.
