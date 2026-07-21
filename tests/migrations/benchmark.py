"""Performance Benchmarks for Migration Subsystem."""
import os
import time
import tracemalloc
from pathlib import Path
from dataclasses import dataclass

from app.migrations.registry import MigrationRegistry
from app.migrations.manifest import MigrationManifest, BaseMigration
from app.migrations.metadata import JsonMetadataProvider
from app.migrations.audit import FileMigrationLogger, MigrationAuditEvent, MigrationEventType
from app.migrations.manager import MigrationManager, MigrationContext
from app.constants import DESKTOP_VERSION
from datetime import datetime, timezone

def generate_mock_migrations(count: int):
    migs = []
    for i in range(count):
        mig_id = f"Migration{i:04d}"
        class MockMig(BaseMigration):
            manifest = MigrationManifest(
                migration_id=mig_id, component="config", name=mig_id, description="desc", requires_schema=i, produces_schema=i+1, author="test", date="2026-01-01", checksum="chk", can_rollback=False
            )
            def migrate(self) -> int: return self.manifest.produces_schema
        migs.append(MockMig)
    return migs

def run_benchmarks():
    print("--- Performance Benchmarks ---")
    tracemalloc.start()
    
    # 1. Registry Discovery
    start_time = time.time()
    reg = MigrationRegistry()
    migs = generate_mock_migrations(250)
    for m in migs:
        reg.register(m)
    reg.validate()
    end_time = time.time()
    print(f"Registry Discovery (250 items): {(end_time - start_time) * 1000:.2f} ms")
    
    # 2. Metadata Load/Save
    meta_file = Path("bench_meta.json")
    if meta_file.exists(): meta_file.unlink()
    
    provider = JsonMetadataProvider(meta_file)
    schemas = {"config": 250, "history": 10, "plugin": 5}
    
    start_time = time.time()
    provider.save(schemas)
    end_time = time.time()
    print(f"Metadata Save (3 components): {(end_time - start_time) * 1000:.2f} ms")
    
    start_time = time.time()
    provider.load()
    end_time = time.time()
    print(f"Metadata Load (3 components): {(end_time - start_time) * 1000:.2f} ms")
    
    if meta_file.exists(): meta_file.unlink()

    # 3. Audit Append Latency
    audit_file = Path("bench_audit.log")
    if audit_file.exists(): audit_file.unlink()
    
    logger = FileMigrationLogger(audit_file)
    event = MigrationAuditEvent(
        timestamp=datetime.now(timezone.utc),
        event_type=MigrationEventType.MIGRATION_SUCCESS,
        application_version=DESKTOP_VERSION,
        metadata_format_version=1,
        migration_id="M1"
    )
    
    start_time = time.time()
    for _ in range(100):
        logger.log(event)
    end_time = time.time()
    print(f"Audit Append (100 events): {(end_time - start_time) * 1000:.2f} ms")
    
    if audit_file.exists(): audit_file.unlink()
    
    # Memory Check
    current, peak = tracemalloc.get_traced_memory()
    print(f"Peak Memory Usage: {peak / 1024:.2f} KB")
    tracemalloc.stop()

if __name__ == "__main__":
    run_benchmarks()
