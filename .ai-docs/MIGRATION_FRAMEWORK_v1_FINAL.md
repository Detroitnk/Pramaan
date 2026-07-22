# PRAMAAN Migration Framework v1 - Final Specification

**Status**: Migration Framework v1 Certified for integration into PRAMAAN v1.1  
**Phase**: Architecture Frozen (Steps 4A–4G Complete)

## 1. Final Architecture

The PRAMAAN Migration Framework provides an enterprise-grade, forensically sound subsystem for deterministic state updates. The architecture strictly enforces single-responsibility principles across five layered components:

1. **MigrationRegistry**: Read-only catalog of all available migration modules.
2. **MigrationLock**: Process-level concurrency control ensuring mutually exclusive schema migrations.
3. **MigrationMetadata**: Atomic storage layer tracking the exact schema version of every distinct component.
4. **MigrationManager**: The centralized orchestrator executing the logic safely between the boundaries of Registry and Metadata.
5. **MigrationAudit**: Append-only, JSON-Lines forensic trail of all framework operations.

### Flow
`Application` → `MigrationContext` → `MigrationManager.run_migrations()` → `MigrationLock` → Iterates `current_schemas` → Executes `BaseMigration.migrate()` → Updates `MetadataProvider` → Commits `FileMigrationLogger`.

## 2. Public APIs (Frozen)

### `MigrationRegistry`
- `discover(package_name: str)`: Dynamically scans and caches `BaseMigration` subclasses.
- `register(migration_cls)`: Manually injects a migration class.
- `validate()`: Verifies strictly contiguous chains and rejects cyclic or dangling dependencies.
- `get_chain(component, start_schema, target_schema)`: Retrieves the execution order.

### `MigrationContext`
- `registry: MigrationRegistry`
- `current_schemas: Dict[str, int]`
- `metadata_provider: BaseMetadataProvider`
- `audit_logger: BaseMigrationLogger`

### `MigrationManager`
- `run_migrations() -> MigrationResult`: Executes the pipeline safely, yielding deterministic success states.

### `BaseMetadataProvider`
- `load() -> MetadataLoadResult`
- `save(schemas: Dict[str, int]) -> None`

### `BaseMigrationLogger`
- `log(event: MigrationAuditEvent) -> None`

## 3. State Machines

### MetadataState
- `FRESH`: No metadata file exists. The Application implies schema 0.
- `EXISTING`: Metadata loaded successfully, component states parsed.

### MigrationResult
- `success`: Boolean indicating if the full chain concluded flawlessly.
- `updated_schemas`: Safely merged schema states regardless of intermediate failure.
- `should_commit_metadata`: Definitive boolean generated strictly by the `MigrationManager` deciding if `save()` should execute.
- `migrations_executed`: Int counting successful discrete upgrades.

## 4. File Formats

### Migration Metadata (`migration_metadata.json`)
```json
{
  "metadata_format_version": 1,
  "components": {
    "config": 1,
    "history": 2
  }
}
```

### Migration Audit Log (`migration_audit.log` - JSONL)
```json
{"timestamp": "2026-07-20T00:00:00+00:00", "event_type": "session_start", "application_version": "1.1.0", "metadata_format_version": 1, "migration_framework_version": 1, "event_schema_version": 1}
{"timestamp": "2026-07-20T00:00:01+00:00", "event_type": "migration_success", "application_version": "1.1.0", "metadata_format_version": 1, "migration_framework_version": 1, "event_schema_version": 1, "migration_id": "Migration0001", "component": "config", "old_schema": 0, "new_schema": 1}
```

## 5. Component Responsibilities

- **Manager**: Sole owner of the "Commit Policy." It decides *when* and *if* metadata should be flushed.
- **Provider**: Blindly executes I/O via atomic `os.replace`. Never guesses policy.
- **Registry**: Blindly constructs directed graphs of classes. Never executes code.
- **Audit**: Blindly appends immutable strings to a protected file descriptor. Never stalls the Manager on failure.

## 6. Testing Summary

The validation harness rigorously certified the system in Step 4G:
- **Crash Immunity**: Enduring `os._exit(1)` interrupts accurately logs up to the exact millisecond of the kill signal without breaking the JSON lines structure.
- **Atomic Reliability**: Mocked OS-level `PermissionError` halfway through saving preserved historical `migration_metadata.json` unconditionally.
- **Load Resilience**: `threading.Lock()` gracefully serialized 100 concurrent threads attacking the `FileMigrationLogger`.
- **Runtime Analytics**: Registry footprint peaks under `1 MB` even across hundreds of heavily instantiated objects.

## 7. Known Limitations
- Fresh installation loops require the application lifecycle to bootstrap `MigrationContext` correctly with schema 0 for expected core subsystems.

## 8. Future Roadmap (v2+)
- **Migration Framework Version Tracking**: Pushing `migration_framework_version` natively into `migration_metadata.json` for generational backward compatibility tracking.
- **Cloud Metadata Integration**: Constructing a `CloudMetadataProvider` subclass mirroring the local disk strategy.
- **Rollback Orchestration**: Extending the pipeline to execute `can_rollback=True` paths in reverse order.

## 9. Changelog (Steps 4A–4G)
- **Step 4A**: Subsystem isolation created. Core directories established.
- **Step 4B**: Read-only `MigrationRegistry` deployed with strict contiguous validation mapping.
- **Step 4C**: `MigrationLock` introduced (Atomic concurrency gating).
- **Step 4D**: `MigrationManager` and `MigrationContext` contract built. Circular dependencies completely removed.
- **Step 4E**: `JsonMetadataProvider` forged featuring resilient `os.replace` behavior.
- **Step 4F**: Append-only `MigrationAuditLogger` built ensuring forensic immutability via `MigrationAuditEvent`.
- **Step 4G**: Release Candidate verified across integration, OS kill loops, and performance pipelines.
