"""Custom exceptions for the Migration Registry."""

class MigrationRegistryError(Exception):
    """Base exception for all migration registry errors."""
    pass

class DuplicateMigrationError(MigrationRegistryError):
    """Raised when a migration ID, requires_schema, or produces_schema is duplicated."""
    pass

class InvalidManifestError(MigrationRegistryError):
    """Raised when a migration manifest fails structural validation."""
    pass

class BrokenMigrationChainError(MigrationRegistryError):
    """Raised when a migration dependency chain is missing links or cannot reach the target."""
    pass

class MigrationDiscoveryError(MigrationRegistryError):
    """Raised when discovery fails to import or inspect a migration module."""
    pass

class MigrationMetadataError(MigrationRegistryError):
    """Raised when migration metadata is corrupted, invalid, or fails to save/load."""
    pass

class MigrationLockTimeoutError(MigrationRegistryError):
    """Raised when the MigrationLock cannot be acquired within the timeout period."""
    
    def __init__(self, message: str, pid: str = "Unknown"):
        super().__init__(message)
        self.pid = pid

class MigrationExecutionError(MigrationRegistryError):
    """Raised when a migration script fails to execute."""
    
    def __init__(self, message: str, partial_result: 'MigrationResult'):
        super().__init__(message)
        self.partial_result = partial_result
