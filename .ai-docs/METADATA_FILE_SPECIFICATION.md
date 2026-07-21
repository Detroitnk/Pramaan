# Migration Metadata Specification

This document serves as the permanent specification for the `migration_metadata.json` file on disk. It guarantees backward and forward compatibility for PRAMAAN migrations.

## 1. File Location
The file is strictly managed by `app/platform/paths.py` and is located at:
*   **Installed Mode**: `%APPDATA%/FolderHash/migration_metadata.json`
*   **Portable Mode**: `[APP_DIR]/data/migration_metadata.json`

## 2. JSON Layout (Version 1)
```json
{
  "metadata_format_version": 1,
  "components": {
    "config": 2,
    "history": 1,
    "sessions": 0
  }
}
```

## 3. Field Definitions
*   **`metadata_format_version` (Integer)**: Identifies the structural format of this metadata file. It does *not* track the application version or the component schemas. Currently pinned at `1`.
*   **`components` (Object)**: A dictionary mapping component identifiers to their currently persisted schema version (integer).

## 4. Validation Rules & Constraints
The `JsonMetadataProvider` strictly enforces these rules on load:
*   **Root**: Must be a JSON object.
*   **`metadata_format_version`**: If present, must be an integer. Must be `<= 1` (the maximum version understood by this application). If `> 1`, the application must **halt** and raise `MigrationMetadataError`.
*   **`components`**: Must be a JSON object.
*   **Component Keys**: Must strictly match the regex `^[a-z0-9_]+$` (lowercase snake_case only). Case-sensitivity bugs are prevented by aggressive load-time rejection.
*   **Component Values**: Must be integers `>= 0`.

## 5. Compatibility Guarantees & Future Extension
*   **Missing File**: Treated as `MetadataState.FRESH`. The manager will execute all migrations from schema `0`.
*   **Missing Component**: Handled transparently by the orchestrator (treated as schema `0`).
*   **Unknown Component (Extraneous Data)**: The manager safely ignores components listed in the metadata that do not have active migrations in the registry.
*   **Future Schema Versions (Downgrade Protection)**: If the metadata indicates a component is at schema `99`, but the application's registry only knows up to schema `4`, the `MigrationManager` will explicitly raise `MigrationExecutionError` to protect the newer data from being corrupted by the older binary.
*   **Adding New Fields**: Future extensions to the format (e.g., adding `last_migrated_date` at the root) require bumping `metadata_format_version` only if the change breaks backward compatibility. Additive non-breaking fields do not require a version bump.
