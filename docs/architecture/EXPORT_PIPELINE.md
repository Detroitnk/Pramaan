# Export Pipeline Architecture

This document describes the design of PRAMAAN's Export Engine V2. The pipeline is responsible for gathering requested files, resolving data, orchestrating formats, generating documents, and emitting cryptographic manifests.

## 1. Contracts & Interfaces (pp/services/export/contracts.py)
All interaction with the export subsystem happens through explicit data transfer objects (DTOs) and enums:
- ExportRequest: Defines the user's intent (selected files, destination, format, metadata).
- ExportResult: Defines the output (success, path, byte size, errors).
- ExportFormat: Enum mapping to PDF, DOCX, CSV, JSON, TXT, HTML.

## 2. Integration Layer (pp/services/export/facade.py)
The ExportFacade decouples the UI from the underlying business logic.
- Takes the ExportRequest.
- Orchestrates resolution, mapping, and the Engine.
- Contains the ManifestGenerator which embeds cryptographic proof into the exports.

## 3. Data Resolution & Mapping (pp/services/export/resolver.py, pp/services/export/mapper.py)
- **Resolver**: Filters and selects FileRecord items from the database based on the ExportRequest scope.
- **Mapper**: Transforms raw database objects and manifest dictionaries into a cohesive ReportData structure. ReportData acts as a unified state for all renderers.

## 4. Engine & Dispatch (pp/services/export/engine.py)
The core orchestrator evaluates the format against the **Renderer Registry**.
The engine separates execution into distinct pipelines using PipelineType:
- **PipelineType.DOCUMENT**: Executes the LayoutEngine and PaginationEngine for physical page flow (used by PDF Renderer and DOCX Renderer).
- **PipelineType.DATA**: Bypasses pagination and streams flat structures directly to disk (used by CSV Renderer, JSON Renderer, TXT Renderer, HTML Renderer).

## 5. Renderer Registry (pp/services/export/renderers/)
Each format implements BaseReportRenderer. Renderers are self-contained classes mapped by format ID in the Registry:
- **PDF Renderer**: Handles eportlab drawing.
- **DOCX Renderer**: Handles python-docx rendering.
- **CSV Renderer**: Handles tabular structure writing.
- **JSON Renderer**: Handles structured serialization.
- **TXT Renderer**: Handles plaintext manifest representation.
- **HTML Renderer**: Generates a self-contained static HTML UI.

## How to Add a New Export Format
1. Add the enum to ExportFormat.
2. Create a renderer implementing BaseReportRenderer in pp/services/export/renderers/.
3. Register it with the **Renderer Registry**.
4. Set the correct PipelineType (DOCUMENT or DATA).
