# Export Pipeline Architecture

This document describes the design of PRAMAAN's export subsystem. This pipeline handles everything from user format selection to generating the final report on disk. It is designed to be highly modular, separating UI concerns, metadata lookup, path normalization, safety validation, and business logic.

## 1. Export Metadata Registry (`app/core/export_metadata.py`)
This module serves as the **Single Source of Truth** for all export formats in PRAMAAN. 
- Defines `ExportFormatMetadata`, an immutable dataclass containing display names, file extensions, dialog filters, and MIME types.
- Provides purely functional lookups like `get_metadata(fmt)` and `default_extension(fmt)`.
- If you are adding a new format (e.g., Markdown or ODT), **this is the only file you need to update** to define its extension and dialog properties.

## 2. Dialog Wrapper (`app/platform/file_dialogs.py`)
To ensure OS-native behavior without polluting business logic:
- `save_file()` accepts the `ExportFormatMetadata` object directly.
- It dynamically generates the compound filter (e.g., `PDF Document (*.pdf);;All Files (*.*)`) and selects the correct initial filter for the native `QFileDialog`.

## 3. Path Normalization (`app/core/export_path.py`)
Pure string manipulation utilities disconnected from any UI or filesystem reads.
- `normalize_export_path(path_str, metadata)`: Safely ensures the target string has the correct extension. It preserves dots in legitimate filenames (e.g., `Report.v2` -> `Report.v2.pdf`), correctly replaces incorrect known extensions (e.g., `.docx` -> `.pdf`), and fully supports compound extensions like `.manifest.json`.
- `update_export_extension(path_str, metadata)`: Used when the user changes the format dropdown in the UI. 

## 4. Validation Layer (`app/core/export_validation.py`)
The safety gatekeeper. This runs immediately before any export worker is spawned.
- `validate_export_destinations(destinations)`: Compiles all target paths and checks for two distinct issues:
  1. **Duplicate Outputs**: Are multiple formats targeting the exact same final file path?
  2. **Existing Files**: Do any of the target files already exist on disk?
- This module returns a structured `ExportValidationResult` which the UI interprets to either block the export or prompt the user using `ConfirmDialog.ask()`.

## 5. UI Orchestration (`app/ui/dialogs/export_dialog.py`)
The `ExportDialog` UI simply coordinates the workflow:
- **Browse**: Opens `save_file()`, normalizes the result using `normalize_export_path`, and populates the UI text box.
- **Format Switch**: Updates the extension cleanly via `update_export_extension()` without destroying manually typed dots.
- **Export Action (`_on_export`)**: 
  1. Compiles target destinations.
  2. Runs them through `validate_export_destinations()`.
  3. Displays `ConfirmDialog` if overwrites are detected.
  4. Only after passing validation does it construct `ExportRequest` objects and spawn the worker on a background thread.

## 6. Export Service & Worker (`app/services/export_service.py`)
The business logic.
- `ExportWorker`: Runs on a background thread. It accepts fully validated `ExportRequest` objects.
- `ExportService`: Uses strategy dispatch (`_FORMAT_METHODS`) to pass data to individual format renderers (e.g., `_export_pdf`, `_export_docx`).
- It completely trusts its `destination` path and opens files strictly for writing (overwriting silently), trusting that the `ExportDialog` has already asked the user via the Validation Layer.

## How to Add a New Export Format
1. Add the enum to `ExportFormat`.
2. Add its configuration to `_METADATA_MAP` in `app/core/export_metadata.py`.
3. Implement the corresponding `_export_<format>` renderer function in `app/services/export_service.py` or `renderers/`.
4. Update UI selections (checkboxes/radio buttons) in `ExportDialog` to allow the user to select it. 
No changes to normalization, validation, or dialog handling are required.
