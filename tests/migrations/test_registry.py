"""Unit tests for the Migration Registry."""
import pytest
from app.migrations.registry import MigrationRegistry
from app.migrations.manifest import MigrationManifest, BaseMigration
from app.migrations.exceptions import MigrationExecutionError

class M1(BaseMigration):
    manifest = MigrationManifest(migration_id="Migration0001", component="config", name="M1", description="desc", requires_schema=0, produces_schema=1, author="test", date="2026-01-01", checksum="chk", can_rollback=False)
    def migrate(self) -> int: return 1

class M2(BaseMigration):
    manifest = MigrationManifest(migration_id="Migration0002", component="config", name="M2", description="desc", requires_schema=1, produces_schema=2, author="test", date="2026-01-01", checksum="chk", can_rollback=False)
    def migrate(self) -> int: return 2

class M3(BaseMigration):
    manifest = MigrationManifest(migration_id="Migration0003", component="config", name="M3", description="desc", requires_schema=2, produces_schema=3, author="test", date="2026-01-01", checksum="chk", can_rollback=False)
    def migrate(self) -> int: return 3

def run_tests():
    print("--- Test Registry ---")
    reg = MigrationRegistry()
    reg.register(M1)
    reg.register(M2)
    reg.register(M3)
    reg.validate()
    
    chain = reg.get_chain("config", 0, 3)
    assert len(chain) == 3
    assert chain[0] == M1
    assert chain[2] == M3
    print("PASS: get_chain")

    from app.migrations.exceptions import BrokenMigrationChainError
    try:
        reg.get_chain("config", 0, 4)
        assert False, "Should raise BrokenMigrationChainError for unreachable target"
    except BrokenMigrationChainError:
        print("PASS: unreachable target raises error")
        
    print("All registry tests passed.")

if __name__ == "__main__":
    run_tests()
