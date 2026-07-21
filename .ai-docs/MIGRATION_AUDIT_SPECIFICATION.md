# Migration Audit Specification

This document defines the permanent contract for PRAMAAN's Migration Audit Logging (Step 4F).

## 1. File Location
*   **Installed Mode**: `%APPDATA%/FolderHash/logs/migration_audit.log`
*   **Portable Mode**: `[APP_DIR]/data/logs/migration_audit.log`

## 2. Forensic Guarantees
*   **Append-Only Strategy**: The logger must *only* ever use `open(file, "a")`.
*   **Tamper Tolerance**: The JSON Lines format tolerates individual corrupt lines. The logger must never attempt to parse, rewrite, or truncate the file. If an adversary injects `%%%%%%`, the next migration event will simply append on the next line.
*   **Resilience**: Logging is best-effort. If the file cannot be written to, a standard application error is logged, but the migration itself is *not* aborted. 

## 3. JSON Lines Schema
Every line is a stringified JSON object conforming to `event_schema_version = 1`.

```json
{
  "timestamp": "2026-07-20T12:00:00.123456+00:00",
  "event_type": "migration_success",
  "application_version": "1.1.0",
  "metadata_format_version": 1,
  "migration_framework_version": 1,
  "event_schema_version": 1,
  "migration_id": "Migration0001",
  "component": "config",
  "old_schema": 0,
  "new_schema": 1,
  "duration_ms": 15,
  "success": true
}
```

### 3.1 Event Types
*   **`session_start`**: Fired when `run_migrations()` begins.
*   **`migration_success`**: Fired when a single migration script executes successfully.
*   **`migration_failure`**: Fired when a migration script raises an exception. Contains `error_type` and a sanitized `error` message string (never full tracebacks).
*   **`session_end`**: Fired in the `finally` block of `run_migrations()`, guaranteeing emission regardless of successful completion or catastrophic failure.

### 3.2 Immutability
The `MigrationAuditEvent` payload is a frozen dataclass. Any additional contextual data must be passed inside the optional `context` dictionary to prevent altering the root schema structure.

## 4. Concurrency & Ordering
All audit logging happens within the broader `MigrationLock` session context. This guarantees that events from separate processes will not interleave. If asynchronous migrations are ever introduced within the *same* process, the `FileMigrationLogger` must acquire a threading lock before appending, but currently, execution is purely linear.

## 5. Future Extension Policy
Any new fields added to the root of the event require incrementing `event_schema_version` only if the change breaks parsing compatibility for downstream consumers. Optional fields or fields added to the `context` dictionary do not require a version bump.
