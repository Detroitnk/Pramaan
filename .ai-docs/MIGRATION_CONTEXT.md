# Migration Context Architecture

## Purpose
The `MigrationContext` is the central architectural contract for the PRAMAAN migration framework. It was introduced during Step 4D (Migration Manager) to strictly decouple execution logic from external dependencies (such as Metadata, Logging, Options, and UI).

## The Anti-Pattern Avoided
Without a context object, the `MigrationManager` constructor or the `run_migrations` signature would need to change continuously as new phases are implemented:

```python
# BAD: API Drift & Constructor Bloat
manager = MigrationManager(
    registry=registry, 
    metadata_provider=metadata, 
    logger=audit_logger, 
    options=options, 
    progress_callback=callback
)
```

By defining the `MigrationContext`, the API for executing migrations is frozen permanently:

```python
# GOOD: Frozen Architectural Boundary
context = MigrationContext(...)
manager = MigrationManager(context)
result = manager.run_migrations()
```

## Contract Fields
The `MigrationContext` is a standard dataclass defined in `app/migrations/manager.py`. It explicitly defines all dependencies that migrations might eventually need:

*   **`registry`**: A fully initialized and statically validated `MigrationRegistry` instance.
*   **`current_schemas`**: A dictionary representing the current active schema of all components prior to migration. This is loaded from `JsonMetadataProvider`.
*   **`metadata_provider`**: Interface (`BaseMetadataProvider`) responsible for loading/saving the schemas securely to disk.
*   **`audit_logger`**: Interface (`BaseMigrationLogger`) for appending structured forensic events to the migration audit trail.
*   **`options`**: (Future) Execution options such as `--dry-run`, `--force`, or `--verbose`.
*   **`progress_callback`**: (Future) An interface to hook into the `MigrationManager` to display UI progress bars during very long migrations without coupling the manager to Qt or other GUI libraries.
*   **`cancellation_token`**: (Future) A thread-safe signal allowing the application to safely request the `MigrationManager` to halt between executing steps in a chain.

## Commit Policy Ownership
The `MigrationManager` owns all business logic for when and if metadata should be committed. The `BaseMetadataProvider` strictly performs I/O operations without deciding policy. The Manager returns `should_commit_metadata=True` in its `MigrationResult` if any progress was made, which the application then fulfills by calling `provider.save()`.

## Extension Policy
If new dependencies are required by the migration framework, they **must** be added as optional fields to the `MigrationContext`. You may not expand the `MigrationManager`'s constructor or `run_migrations()` signature.
