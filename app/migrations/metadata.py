"""Migration Metadata provider layer.

This module defines the persistent source of truth for schema tracking.
It strictly owns reading and writing metadata to disk. It does NOT decide
when or if metadata should be committed; that is owned by the MigrationManager.
"""

import abc
import json
import logging
import os
import re
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Dict

from app.migrations.exceptions import MigrationMetadataError

logger = logging.getLogger(__name__)

class MetadataState(Enum):
    """The detected state of the metadata file."""
    FRESH = "fresh"         # Application has no metadata, assumed fresh or legacy
    LEGACY = "legacy"       # Explicit legacy state if we can detect it (future use)
    EXISTING = "existing"   # Normal operational state with metadata

@dataclass
class MetadataLoadResult:
    """The result of loading metadata."""
    state: MetadataState
    schemas: Dict[str, int]
    metadata_format_version: int = 1


class BaseMetadataProvider(abc.ABC):
    """Interface for migration metadata persistence.
    
    This interface is explicitly frozen to support future storage backends 
    (like SQLite) without modifying the MigrationManager orchestration.
    """
    
    @abc.abstractmethod
    def exists(self) -> bool:
        """Return True if the metadata storage exists."""
        pass

    @abc.abstractmethod
    def validate(self) -> None:
        """Validate the metadata storage integrity.
        
        Raises:
            MigrationMetadataError: If corrupted or invalid.
        """
        pass

    @abc.abstractmethod
    def load(self) -> MetadataLoadResult:
        """Load schemas from persistence.
        
        Raises:
            MigrationMetadataError: If metadata cannot be safely loaded.
        """
        pass

    @abc.abstractmethod
    def save(self, schemas: Dict[str, int]) -> None:
        """Save schemas to persistence atomically.
        
        Raises:
            MigrationMetadataError: If metadata cannot be safely saved.
        """
        pass


class JsonMetadataProvider(BaseMetadataProvider):
    """JSON-backed atomic metadata provider."""
    
    # Strict naming constraint to prevent case-sensitive inconsistencies.
    COMPONENT_PATTERN = re.compile(r"^[a-z0-9_]+$")
    CURRENT_FORMAT_VERSION = 1

    def __init__(self, path: Path):
        self.path = path

    def exists(self) -> bool:
        return self.path.exists()

    def validate(self) -> None:
        # load() inherently performs strict validation.
        self.load()

    def load(self) -> MetadataLoadResult:
        if not self.exists():
            return MetadataLoadResult(
                state=MetadataState.FRESH,
                schemas={},
                metadata_format_version=self.CURRENT_FORMAT_VERSION
            )

        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise MigrationMetadataError(f"Metadata file is corrupted (invalid JSON): {e}") from e
        except OSError as e:
            raise MigrationMetadataError(f"Failed to read metadata file: {e}") from e

        if not isinstance(data, dict):
            raise MigrationMetadataError("Metadata root must be a JSON object.")

        version = data.get("metadata_format_version")
        if version is not None:
            if not isinstance(version, int):
                raise MigrationMetadataError("metadata_format_version must be an integer.")
            if version > self.CURRENT_FORMAT_VERSION:
                raise MigrationMetadataError(
                    f"Unsupported metadata_format_version '{version}'. "
                    f"This application only supports up to version '{self.CURRENT_FORMAT_VERSION}'."
                )

        components = data.get("components")
        if not isinstance(components, dict):
            raise MigrationMetadataError("Metadata must contain a 'components' dictionary.")

        schemas = {}
        for comp, schema_ver in components.items():
            if not isinstance(comp, str) or not self.COMPONENT_PATTERN.match(comp):
                raise MigrationMetadataError(f"Invalid component name '{comp}'. Must match ^[a-z0-9_]+$")
            if not isinstance(schema_ver, int) or schema_ver < 0:
                raise MigrationMetadataError(f"Invalid schema version for '{comp}'. Must be an integer >= 0.")
            schemas[comp] = schema_ver

        return MetadataLoadResult(
            state=MetadataState.EXISTING,
            schemas=schemas,
            metadata_format_version=version or self.CURRENT_FORMAT_VERSION
        )

    def save(self, schemas: Dict[str, int]) -> None:
        for comp, schema_ver in schemas.items():
            if not isinstance(comp, str) or not self.COMPONENT_PATTERN.match(comp):
                raise MigrationMetadataError(f"Invalid component name '{comp}'. Must match ^[a-z0-9_]+$")
            if not isinstance(schema_ver, int) or schema_ver < 0:
                raise MigrationMetadataError(f"Invalid schema version for '{comp}'. Must be an integer >= 0.")

        payload = {
            "metadata_format_version": self.CURRENT_FORMAT_VERSION,
            "components": schemas
        }

        temp_path = self.path.with_suffix(".tmp")
        try:
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=4)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temp_path, self.path)
        except Exception as e:
            # Clean up the temp file if it failed before replace
            try:
                if temp_path.exists():
                    temp_path.unlink()
            except Exception:
                pass
            raise MigrationMetadataError(f"Failed to atomically save metadata: {e}") from e
