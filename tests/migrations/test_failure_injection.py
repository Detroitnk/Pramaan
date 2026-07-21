"""Failure injection tests."""
import os
import tempfile
from pathlib import Path
from unittest import mock

from app.migrations.metadata import JsonMetadataProvider
from app.migrations.exceptions import MigrationMetadataError
from app.migrations.audit import FileMigrationLogger, MigrationAuditEvent, MigrationEventType
from app.constants import DESKTOP_VERSION
from datetime import datetime, timezone

def run_tests():
    print("--- Test Failure Injection ---")
    
    # 1. Atomic Write Failure (os.replace throws PermissionError)
    print("Test 1: os.replace throws PermissionError")
    meta_file = Path("test_inject_meta.json")
    if meta_file.exists(): meta_file.unlink()
    
    # Pre-populate meta_file
    meta_file.write_text('{"metadata_format_version": 1, "components": {"config": 1}}', encoding="utf-8")
    
    provider = JsonMetadataProvider(meta_file)
    
    original_replace = os.replace
    def mock_replace(src, dst):
        raise PermissionError("Simulated Access Denied")
        
    with mock.patch("os.replace", side_effect=mock_replace):
        try:
            provider.save({"config": 2})
            assert False, "Should raise MigrationMetadataError"
        except MigrationMetadataError as e:
            assert "Simulated Access Denied" in str(e)
            print("PASS: PermissionError caught and wrapped")
            
    # Verify metadata file intact
    assert meta_file.read_text(encoding="utf-8") == '{"metadata_format_version": 1, "components": {"config": 1}}'
    
    # Verify temp file cleaned (we check if any .tmp exists)
    tmp_files = list(Path(".").glob("*.tmp"))
    assert len(tmp_files) == 0
    print("PASS: Atomic state preserved and temp file cleaned")

    if meta_file.exists(): meta_file.unlink()

    # 2. Read-Only Filesystem for audit logging
    print("\nTest 2: Read-Only Filesystem Audit Log")
    audit_file = Path("test_readonly_audit.log")
    audit_file.write_text("{}", encoding="utf-8")
    
    # Make it read-only
    os.chmod(audit_file, 0o444)
    
    logger = FileMigrationLogger(audit_file)
    event = MigrationAuditEvent(
        timestamp=datetime.now(timezone.utc),
        event_type=MigrationEventType.SESSION_START,
        application_version=DESKTOP_VERSION,
        metadata_format_version=1
    )
    
    try:
        # FileMigrationLogger catches all exceptions and logs them to python logger,
        # so it should NOT crash the app.
        logger.log(event)
        print("PASS: FileMigrationLogger suppresses write errors safely")
    finally:
        os.chmod(audit_file, 0o666)
        if audit_file.exists(): audit_file.unlink()

if __name__ == "__main__":
    run_tests()
