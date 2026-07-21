import os
import json
from pathlib import Path
from datetime import datetime, timezone
from dataclasses import asdict

from app.migrations.audit import FileMigrationLogger, MigrationAuditEvent, MigrationEventType
from app.migrations.exceptions import MigrationExecutionError
from app.migrations.manifest import MigrationManifest, BaseMigration
from app.migrations.registry import MigrationRegistry
from app.migrations.manager import MigrationManager, MigrationContext
from app.constants import DESKTOP_VERSION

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

class M2(BaseMigration):
    manifest = MigrationManifest(
        migration_id="Migration0002",
        component="config",
        requires_schema=1,
        produces_schema=2,
        author="test",
        date="2026-07-20",
        checksum="bbb",
        name="Test 2",
        description="Failing test migration",
        can_rollback=False
    )
    def migrate(self) -> None:
        raise ValueError("Simulated failure")

def run_tests():
    test_file = Path("test_migration_audit.log")
    if test_file.exists():
        test_file.unlink()
        
    logger = FileMigrationLogger(test_file)
    
    # Test 1: Audit file missing -> Created automatically
    print("--- Test 1: Audit file creation ---")
    event = MigrationAuditEvent(
        timestamp=datetime.now(timezone.utc),
        event_type=MigrationEventType.SESSION_START,
        application_version=DESKTOP_VERSION,
        metadata_format_version=1
    )
    logger.log(event)
    assert test_file.exists()
    print("PASS")

    # Test 2: Audit file exists -> Append only
    print("\n--- Test 2: Append Only ---")
    event2 = MigrationAuditEvent(
        timestamp=datetime.now(timezone.utc),
        event_type=MigrationEventType.MIGRATION_SUCCESS,
        application_version=DESKTOP_VERSION,
        metadata_format_version=1,
        migration_id="Migration0001",
        component="config",
        old_schema=0,
        new_schema=1,
        success=True
    )
    logger.log(event2)
    lines = test_file.read_text(encoding="utf-8").strip().split('\n')
    assert len(lines) == 2
    assert "session_start" in lines[0]
    assert "migration_success" in lines[1]
    print("PASS")

    # Test 3: Existing corrupted line -> New entries still appended
    print("\n--- Test 3: Corrupted Line Resilience ---")
    with open(test_file, "a", encoding="utf-8") as f:
        f.write("%%%%% BAD LINE %%%%%\n")
    
    logger.log(event)
    lines = test_file.read_text(encoding="utf-8").strip().split('\n')
    assert len(lines) == 4
    assert lines[2] == "%%%%% BAD LINE %%%%%"
    assert "session_start" in lines[3]
    print("PASS")

    # Test 4 & 5: Full integration test
    print("\n--- Test 4 & 5: Manager Integration (Success, Failure, Interruption) ---")
    if test_file.exists():
        test_file.unlink() # Reset for clean testing
        
    registry = MigrationRegistry()
    registry.register(M1)
    registry.register(M2)
    registry.validate()
    
    ctx = MigrationContext(registry=registry, current_schemas={"config": 0}, audit_logger=logger)
    mgr = MigrationManager(ctx)
    
    try:
        mgr.run_migrations()
        assert False, "Should raise MigrationExecutionError"
    except MigrationExecutionError as e:
        print(f"Caught expected error: {e}")
        
    lines = test_file.read_text(encoding="utf-8").strip().split('\n')
    # Should contain: SESSION_START, MIGRATION_SUCCESS (M1), MIGRATION_FAILURE (M2), SESSION_END
    assert len(lines) == 4
    assert "session_start" in lines[0]
    assert "migration_success" in lines[1]
    assert "migration_failure" in lines[2]
    assert "ValueError" in lines[2]
    assert "session_end" in lines[3]
    
    # Verify valid JSON
    for line in lines:
        parsed = json.loads(line)
        assert parsed["application_version"] == DESKTOP_VERSION
        assert parsed["metadata_format_version"] == 1
    
    print("PASS")

    import concurrent.futures
    import time
    
    print("\n--- Test 6: Concurrency and Ordering ---")
    if test_file.exists():
        test_file.unlink()
        
    def worker(i):
        evt = MigrationAuditEvent(
            timestamp=datetime.now(timezone.utc),
            event_type=MigrationEventType.MIGRATION_SUCCESS,
            application_version=DESKTOP_VERSION,
            metadata_format_version=1,
            migration_id=f"M{i}",
        )
        # Sleep slightly to encourage interleaving if not append-safe
        time.sleep(0.01)
        logger.log(evt)
        
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        list(executor.map(worker, range(100)))
        
    lines = test_file.read_text(encoding="utf-8").strip().split('\n')
    assert len(lines) == 100
    for line in lines:
        parsed = json.loads(line)
        assert parsed["event_type"] == "migration_success"
        assert parsed["migration_id"].startswith("M")
    print("PASS")

    print("\n--- Test 7: 1000 Events + Force Kill Application ---")
    if test_file.exists():
        test_file.unlink()
        
    script_path = Path("kill_test.py")
    script_content = f'''import sys
import os
import time
from pathlib import Path
from datetime import datetime, timezone
from app.migrations.audit import FileMigrationLogger, MigrationAuditEvent, MigrationEventType
from app.constants import DESKTOP_VERSION

logger = FileMigrationLogger(Path("{test_file.name}"))
for i in range(1000):
    evt = MigrationAuditEvent(
        timestamp=datetime.now(timezone.utc),
        event_type=MigrationEventType.MIGRATION_SUCCESS,
        application_version=DESKTOP_VERSION,
        metadata_format_version=1,
        migration_id=f"M{{i}}",
    )
    logger.log(evt)
    if i == 500:
        # Simulate abrupt OS kill halfway
        os._exit(1)
'''
    script_path.write_text(script_content, encoding="utf-8")
    
    import subprocess
    env = os.environ.copy()
    env["PYTHONPATH"] = "."
    result = subprocess.run(["python", "kill_test.py"], env=env, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Subprocess output: {result.stdout} {result.stderr}")
    
    lines = test_file.read_text(encoding="utf-8").strip().split('\n')
    assert len(lines) == 501, f"Expected 501 lines, got {len(lines)}. Subprocess output: {result.stdout} {result.stderr}"
    
    for line in lines:
        try:
            parsed = json.loads(line)
        except json.JSONDecodeError:
            # If the last line is partial, that is acceptable in a force kill
            if line == lines[-1]:
                break
            assert False, "Non-last line failed to parse"
    
    print("PASS")
    
    if script_path.exists():
        script_path.unlink()
    if test_file.exists():
        test_file.unlink()

if __name__ == "__main__":
    run_tests()
