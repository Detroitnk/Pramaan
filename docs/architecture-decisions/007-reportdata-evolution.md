# ADR-0003: ReportData Domain Model Evolution

## Status
Accepted

## Context
During the Phase 3 migration of the Export Engine (specifically preparing for the JSON exporter), we identified a critical architectural gap: `ReportData` lacked the necessary verification and duplicate metrics required to produce parity JSON exports. 

The legacy JSON exporter produced a highly structured schema including `verify_summary` and `duplicate_analysis`. However, `ReportData` (the single source of truth for V2 renderers) only contained flat scan properties (e.g., `total_files_discovered`) and had no representation of verification outcomes or duplicate groupings. 

Furthermore, the legacy exporter relied on Request metadata (`export_source`) to conditionally output duplicate groups. The V2 architecture strictly isolates renderers from Request metadata.

## Decision
We decided to evolve `ReportData` by introducing **Optional Nested Domain DTOs** instead of expanding the root object with flat properties or passing request metadata to the renderers.

1. **New DTOs**: We introduced strongly-typed dataclasses: `ReportScanSummary`, `ReportVerifySummary`, `ReportDuplicateSummary`, and `ReportDuplicateGroup`.
2. **Composition**: These are composed into `ReportData` as `Optional` fields.
3. **Data Mapping**: The `ReportDataMapper` translates the `ExportRequest.source` flag into the *presence* or *absence* of these DTOs.
4. **Renderer Isolation**: The JSON Renderer will simply serialize the optional DTOs if they are present. It no longer needs to inspect `ExportRequest`.
5. **Backwards Compatibility**: Existing flat metric fields (`total_files_discovered`, etc.) were **retained temporarily** to avoid breaking `LayoutEngine` and physical renderers (PDF/DOCX) during the migration. 

## Consequences

**Positive:**
- **Zero Blast Radius**: Physical renderers (PDF, DOCX) and the new CSV renderer remain completely unaffected. They do not read the new optional summaries.
- **SRP & OCP Maintained**: `ReportData` remains a clean domain model. The new nested DTOs provide an infinitely scalable structure for future API integrations or Plugins.
- **Request Decoupling**: Renderers remain blissfully ignorant of the UI/Request state. They only render the payload they receive.

**Negative / Technical Debt:**
- **Temporary Duplication**: Because we retained the legacy flat fields (`total_files_discovered`), the `ReportDataMapper` currently populates both the flat fields and the `ReportScanSummary` object.

## Future Action
Once the JSON, TXT, and HTML renderers are successfully migrated and stabilized, a dedicated cleanup sprint will be executed to remove the legacy flat metric fields from `ReportData` and update `LayoutEngine` to consume `data.scan_summary` exclusively.
