"""Integration tests for MigrationManager."""
import os
import json
from pathlib import Path

from app.migrations.registry import MigrationRegistry
from app.migrations.manifest import MigrationManifest, BaseMigration
from app.migrations.metadata import JsonMetadataProvider, MetadataState
from app.migrations.audit import FileMigrationLogger
from app.migrations.manager import MigrationManager, MigrationContext, MigrationExecutionError

class M1(BaseMigration):
    manifest = MigrationManifest(migration_id="Migration0001", component="history", name="M1", description="desc", requires_schema=0, produces_schema=1, author="test", date="2026-01-01", checksum="chk", can_rollback=False)
    def migrate(self) -> int: return 1

class M2(BaseMigration):
    manifest = MigrationManifest(migration_id="Migration0002", component="history", name="M2", description="desc", requires_schema=1, produces_schema=2, author="test", date="2026-01-01", checksum="chk", can_rollback=False)
    def migrate(self) -> int: raise ValueError("Simulated failure midway")

def run_tests():
    print("--- Test Manager Integration ---")
    meta_file = Path("test_meta.json")
    audit_file = Path("test_audit.log")
    
    if meta_file.exists(): meta_file.unlink()
    if audit_file.exists(): audit_file.unlink()

    reg = MigrationRegistry()
    reg.register(M1)
    reg.register(M2)
    reg.validate()
    
    provider = JsonMetadataProvider(meta_file)
    load_res = provider.load()
    
    audit_logger = FileMigrationLogger(audit_file)
    
    schemas = load_res.schemas.copy()
    if not schemas:
        schemas = {"history": 0}

    ctx = MigrationContext(
        registry=reg,
        current_schemas=schemas,
        metadata_provider=provider,
        audit_logger=audit_logger
    )
    
    mgr = MigrationManager(ctx)
    
    # Simulate fresh install -> failure halfway
    try:
        mgr.run_migrations()
        assert False, "Should raise MigrationExecutionError"
    except MigrationExecutionError as e:
        print("PASS: Partial failure raises error")
        assert e.partial_result is not None
        assert e.partial_result.updated_schemas["history"] == 1
        assert e.partial_result.should_commit_metadata is True
        
        # Save metadata simulating the application loop
        if e.partial_result.should_commit_metadata:
            provider.save(e.partial_result.updated_schemas)
            
    # Verify metadata saved correctly (history = 1)
    load_res2 = provider.load()
    assert load_res2.schemas["history"] == 1
    print("PASS: Metadata saved successfully upon partial failure")
    
    # Audit should have SESSION_START, MIGRATION_SUCCESS, MIGRATION_FAILURE, SESSION_END
    lines = audit_file.read_text(encoding="utf-8").strip().split("\n")
    assert len(lines) == 4
    assert "session_start" in lines[0]
    assert "migration_success" in lines[1]
    assert "migration_failure" in lines[2]
    assert "session_end" in lines[3]
    print("PASS: Audit trail correct")
    
    if meta_file.exists(): meta_file.unlink()
    if audit_file.exists(): audit_file.unlink()

if __name__ == "__main__":
    run_tests()
