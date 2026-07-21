"""Migration manifest and base class definitions."""

import abc
import datetime
import re
from dataclasses import dataclass
from typing import ClassVar

from app.migrations.exceptions import InvalidManifestError


@dataclass(frozen=True)
class MigrationManifest:
    """Strictly validates and holds metadata for a migration.
    
    Fields:
        migration_id: Unique identifier (e.g., "Migration0001").
        component: The persistent subsystem this migration targets (e.g., "config", "history").
        name: Human-readable name.
        description: Detailed explanation of the migration's purpose and side effects.
        requires_schema: The schema version required before this runs.
        produces_schema: The schema version produced after this runs.
        author: The author or system generating this migration.
        date: ISO-8601 formatted date (YYYY-MM-DD).
        checksum: SHA-256 hash of the migration payload or script.
        can_rollback: Boolean indicating if a rollback is technically supported.
    """

    migration_id: str
    component: str
    name: str
    description: str
    requires_schema: int
    produces_schema: int
    author: str
    date: str
    checksum: str
    can_rollback: bool

    def __post_init__(self) -> None:
        """Validate manifest fields against strict architectural rules.
        
        Raises:
            InvalidManifestError: If any field fails validation constraints.
        """
        if not self.migration_id or not isinstance(self.migration_id, str):
            raise InvalidManifestError("migration_id must be a non-empty string.")
        
        if not re.match(r"^Migration\d{4}$", self.migration_id):
            raise InvalidManifestError(
                f"Invalid migration_id '{self.migration_id}'. Must match pattern 'Migration0001'."
            )
            
        if not self.component or not str(self.component).strip():
            raise InvalidManifestError("component must not be empty.")

        if not self.name or not str(self.name).strip():
            raise InvalidManifestError("name must not be empty.")
            
        if not getattr(self, "description", None) or not str(self.description).strip():
            raise InvalidManifestError("description must not be empty.")
            
        if not isinstance(self.requires_schema, int) or self.requires_schema < 0:
            raise InvalidManifestError("requires_schema must be an integer >= 0.")
            
        if not isinstance(self.produces_schema, int):
            raise InvalidManifestError("produces_schema must be an integer.")
            
        if self.produces_schema <= self.requires_schema:
            raise InvalidManifestError("produces_schema must be strictly greater than requires_schema.")
            
        if not self.author or not str(self.author).strip():
            raise InvalidManifestError("author must not be empty.")
            
        if not self.checksum or not str(self.checksum).strip():
            raise InvalidManifestError("checksum must not be empty.")
            
        try:
            datetime.date.fromisoformat(self.date)
        except (ValueError, TypeError):
            raise InvalidManifestError(f"Invalid date '{self.date}'. Must be ISO-8601 (YYYY-MM-DD).")


class BaseMigration(abc.ABC):
    """Abstract base class for all migrations.
    
    The Migration Registry guarantees it will NEVER instantiate this class 
    or call its methods. It exists strictly to define the structural contract.
    """
    
    manifest: ClassVar[MigrationManifest]

    @abc.abstractmethod
    def migrate(self, *args, **kwargs) -> None:
        """Perform the migration. Must be implemented by subclasses."""
        pass
