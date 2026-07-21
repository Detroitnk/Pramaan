"""Migration Registry Package.

Provides a passive, strictly read-only catalog for discovering, validating,
and ordering migrations. Does not execute migrations or touch state.
"""

from .exceptions import (
    BrokenMigrationChainError,
    DuplicateMigrationError,
    InvalidManifestError,
    MigrationDiscoveryError,
    MigrationLockTimeoutError,
    MigrationRegistryError,
)
from .lock import MigrationLock
from .manager import MigrationContext, MigrationManager, MigrationResult
from .manifest import BaseMigration, MigrationManifest
from .registry import MigrationRegistry

__all__ = [
    "BaseMigration",
    "BrokenMigrationChainError",
    "DuplicateMigrationError",
    "InvalidManifestError",
    "MigrationContext",
    "MigrationDiscoveryError",
    "MigrationExecutionError",
    "MigrationLock",
    "MigrationLockTimeoutError",
    "MigrationManager",
    "MigrationManifest",
    "MigrationRegistry",
    "MigrationRegistryError",
    "MigrationResult",
]
