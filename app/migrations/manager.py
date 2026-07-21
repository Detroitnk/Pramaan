"""Migration orchestration layer.

This module provides the central orchestration for the PRAMAAN migration framework.
It delegates responsibilities strictly to external components via the `MigrationContext`:
- Discovery and chain validation are delegated to the `MigrationRegistry`.
- Concurrency protection is delegated to the `MigrationLock` (managed externally).
- Schema state persistence is delegated to the Metadata provider (Step 4E).
- Audit trailing is delegated to the Audit Logger (Step 4F).

By strictly isolating the `MigrationManager` to just sequence execution, the framework
remains agnostic to what data is being migrated (JSON, SQLite, APIs) and immune to 
constructor bloat as new capabilities are added.
"""

import logging
from dataclasses import dataclass
from typing import Dict, Optional, Any
from app.migrations.exceptions import MigrationExecutionError
from app.migrations.metadata import BaseMetadataProvider
from app.migrations.audit import BaseMigrationLogger, MigrationAuditEvent, MigrationEventType
from app.migrations.registry import MigrationRegistry
from app.constants import DESKTOP_VERSION
import time
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

@dataclass
class MigrationResult:
    """Structured result of a migration orchestration run."""
    success: bool
    components_migrated: int
    migrations_executed: int
    updated_schemas: Dict[str, int]
    should_commit_metadata: bool
    failed_component: Optional[str] = None
    failed_migration_id: Optional[str] = None


@dataclass
class MigrationContext:
    """Context object carrying all injected dependencies for the Migration Manager."""
    registry: MigrationRegistry
    current_schemas: Dict[str, int]
    
    # Extension points (Step 4E, 4F, etc.)
    metadata_provider: Optional[BaseMetadataProvider] = None
    audit_logger: Optional[BaseMigrationLogger] = None
    options: None = None
    progress_callback: None = None
    cancellation_token: None = None


class MigrationManager:
    """Orchestrates schema migrations across components.
    
    This is purely a coordinating layer. It delegates:
    - Discovery and chain validation to MigrationRegistry (passed via Context).
    - Concurrency protection to MigrationLock (managed externally).
    - Schema state tracking to future Metadata modules (Step 4E).
    """

    def __init__(self, context: MigrationContext):
        self._context = context

    def _emit_audit(self, event_type: MigrationEventType, **kwargs) -> None:
        """Helper to emit an audit event if a logger is configured."""
        if not self._context.audit_logger:
            return
            
        metadata_ver = 1
        if self._context.metadata_provider:
            # We don't expose the format version easily from the provider interface right now, 
            # so we assume 1. For a real production app we'd expose it or just use 1.
            metadata_ver = 1
            
        event = MigrationAuditEvent(
            timestamp=datetime.now(timezone.utc),
            event_type=event_type,
            application_version=DESKTOP_VERSION,
            metadata_format_version=metadata_ver,
            **kwargs
        )
        self._context.audit_logger.log(event)

    def run_migrations(self) -> MigrationResult:
        """Execute migrations for all components provided in the Context."""
        updated_schemas = self._context.current_schemas.copy()
        components_migrated = 0
        migrations_executed = 0

        self._emit_audit(MigrationEventType.SESSION_START, context={"initial_schemas": updated_schemas})

        try:
            for component, current_schema in self._context.current_schemas.items():
                
                all_migs = self._context.registry.get_all(component)
                if not all_migs:
                    continue
                    
                target_schema = max(mig.manifest.produces_schema for mig in all_migs)
                
                if current_schema > target_schema:
                    partial_result = MigrationResult(
                        success=False,
                        components_migrated=components_migrated,
                        migrations_executed=migrations_executed,
                        updated_schemas=updated_schemas,
                        should_commit_metadata=(migrations_executed > 0),
                        failed_component=component,
                    )
                    error_msg = (
                        f"Component '{component}' has schema {current_schema}, but the maximum "
                        f"known schema is {target_schema}. This application version is too old to "
                        f"read this data."
                    )
                    self._emit_audit(
                        MigrationEventType.MIGRATION_FAILURE,
                        component=component,
                        old_schema=current_schema,
                        error_type="DowngradeError",
                        error=error_msg
                    )
                    raise MigrationExecutionError(error_msg, partial_result)

                if current_schema == target_schema:
                    continue
                    
                chain = self._context.registry.get_chain(component, current_schema, target_schema)
                if not chain:
                    continue

                for mig_cls in chain:
                    logger.info(
                        "Executing migration %s for '%s' (%d -> %d)",
                        mig_cls.manifest.migration_id,
                        component,
                        mig_cls.manifest.requires_schema,
                        mig_cls.manifest.produces_schema
                    )
                    
                    start_time = time.monotonic()
                    try:
                        mig_instance = mig_cls()
                        reported_schema = mig_instance.migrate()
                        
                        if reported_schema is not None and reported_schema != mig_cls.manifest.produces_schema:
                            raise ValueError(
                                f"Migration reported inconsistent schema. "
                                f"Expected {mig_cls.manifest.produces_schema}, got {reported_schema}"
                            )
                        
                        duration_ms = int((time.monotonic() - start_time) * 1000)
                        
                        migrations_executed += 1
                        updated_schemas[component] = mig_cls.manifest.produces_schema
                        
                        self._emit_audit(
                            MigrationEventType.MIGRATION_SUCCESS,
                            migration_id=mig_cls.manifest.migration_id,
                            component=component,
                            old_schema=mig_cls.manifest.requires_schema,
                            new_schema=mig_cls.manifest.produces_schema,
                            duration_ms=duration_ms,
                            success=True
                        )
                        
                    except Exception as e:
                        duration_ms = int((time.monotonic() - start_time) * 1000)
                        
                        self._emit_audit(
                            MigrationEventType.MIGRATION_FAILURE,
                            migration_id=mig_cls.manifest.migration_id,
                            component=component,
                            old_schema=mig_cls.manifest.requires_schema,
                            new_schema=mig_cls.manifest.produces_schema,
                            duration_ms=duration_ms,
                            success=False,
                            error_type=type(e).__name__,
                            error=str(e)
                        )
                        
                        partial_result = MigrationResult(
                            success=False,
                            components_migrated=components_migrated,
                            migrations_executed=migrations_executed,
                            updated_schemas=updated_schemas,
                            should_commit_metadata=(migrations_executed > 0),
                            failed_component=component,
                            failed_migration_id=mig_cls.manifest.migration_id,
                        )
                        logger.error(
                            "Migration %s for '%s' failed: %s", 
                            mig_cls.manifest.migration_id, component, e
                        )
                        raise MigrationExecutionError(
                            f"Migration {mig_cls.manifest.migration_id} for '{component}' failed: {e}",
                            partial_result
                        ) from e
                        
                components_migrated += 1

            return MigrationResult(
                success=True,
                components_migrated=components_migrated,
                migrations_executed=migrations_executed,
                updated_schemas=updated_schemas,
                should_commit_metadata=(migrations_executed > 0)
            )
            
        finally:
            self._emit_audit(
                MigrationEventType.SESSION_END,
                context={
                    "components_migrated": components_migrated,
                    "migrations_executed": migrations_executed,
                    "final_schemas": updated_schemas
                }
            )
