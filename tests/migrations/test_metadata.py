import os
import json
from pathlib import Path

from app.migrations.metadata import JsonMetadataProvider, MetadataState
from app.migrations.exceptions import MigrationMetadataError
from app.migrations.manifest import MigrationManifest, BaseMigration
from app.migrations.registry import MigrationRegistry
from app.migrations.manager import MigrationManager, MigrationContext

class M1(BaseMigration):
    manifest = MigrationManifest(
        migration_id="Migration0001",
        component="config",
        requires_schema=0,
        produces_schema=1,
        author="test",
        date="2026-07-20",
        checksum="aaa",
        name="Test 1",
        description="First test migration",
        can_rollback=False
    )
    def migrate(self) -> None:
        pass

def run_tests():
    test_file = Path("test_migration_metadata.json")
    if test_file.exists():
        test_file.unlink()
        
    provider = JsonMetadataProvider(test_file)
    
    print("--- Test 1: Fresh Installation ---")
    res = provider.load()
    assert res.state == MetadataState.FRESH
    assert res.schemas == {}
    print("PASS")

    print("\n--- Test 2: Save and Load Existing ---")
    provider.save({"config": 1})
    res = provider.load()
    assert res.state == MetadataState.EXISTING
    assert res.schemas == {"config": 1}
    assert res.metadata_format_version == 1
    print("PASS")

    print("\n--- Test 3: Corrupted Metadata (Bad JSON) ---")
    test_file.write_text("{bad json: true", encoding="utf-8")
    try:
        provider.load()
        assert False, "Should raise MigrationMetadataError"
    except MigrationMetadataError as e:
        print(f"Caught expected error: {e}")
    print("PASS")

    print("\n--- Test 4: Valid JSON, Invalid Component Name ---")
    test_file.write_text(json.dumps({"metadata_format_version": 1, "components": {"BAD_NAME!": 1}}), encoding="utf-8")
    try:
        provider.load()
        assert False, "Should raise MigrationMetadataError"
    except MigrationMetadataError as e:
        print(f"Caught expected error: {e}")
    print("PASS")

    print("\n--- Test 5: Future Schema Rejection ---")
    # Simulate a scenario where metadata says config=999, but highest migration is config=1
    test_file.write_text(json.dumps({"metadata_format_version": 1, "components": {"config": 999}}), encoding="utf-8")
    res = provider.load()
    
    registry = MigrationRegistry()
    registry.register(M1)
    registry.validate()
    
    ctx = MigrationContext(registry=registry, current_schemas=res.schemas, metadata_provider=provider)
    mgr = MigrationManager(ctx)
    
    try:
        mgr.run_migrations()
        assert False, "Should raise MigrationExecutionError due to future schema"
    except Exception as e:
        print(f"Caught expected error: {type(e).__name__} - {e}")
        assert "is too old to read this data" in str(e)
    print("PASS")

    print("\n--- Test 6: Unsupported Metadata Format Version ---")
    test_file.write_text(json.dumps({"metadata_format_version": 999, "components": {"config": 1}}), encoding="utf-8")
    try:
        provider.load()
        assert False, "Should raise MigrationMetadataError for unsupported format"
    except MigrationMetadataError as e:
        print(f"Caught expected error: {e}")
        assert "Unsupported metadata_format_version" in str(e)
    print("PASS")

    if test_file.exists():
        test_file.unlink()

if __name__ == "__main__":
    run_tests()
