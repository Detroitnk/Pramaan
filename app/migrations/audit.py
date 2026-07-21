"""Migration Audit Logging layer.

This module provides a forensically sound, append-only JSON Lines 
audit trail for tracking schema migrations. It leverages an immutable 
event model to ensure compatibility and robustness.
"""

import abc
import json
import logging
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional, Dict, Any

from app.constants import DESKTOP_VERSION

logger = logging.getLogger(__name__)

class MigrationEventType(Enum):
    SESSION_START = "session_start"
    MIGRATION_SUCCESS = "migration_success"
    MIGRATION_FAILURE = "migration_failure"
    SESSION_END = "session_end"

@dataclass(frozen=True)
class MigrationAuditEvent:
    """Immutable event payload for the migration audit log."""
    timestamp: datetime
    event_type: MigrationEventType
    application_version: str
    metadata_format_version: int
    migration_framework_version: int = 1
    event_schema_version: int = 1
    
    # Optional fields
    migration_id: Optional[str] = None
    component: Optional[str] = None
    old_schema: Optional[int] = None
    new_schema: Optional[int] = None
    duration_ms: Optional[int] = None
    success: Optional[bool] = None
    error_type: Optional[str] = None
    error: Optional[str] = None
    context: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to a JSON-serializable dictionary."""
        d = asdict(self)
        d["timestamp"] = self.timestamp.isoformat()
        d["event_type"] = self.event_type.value
        # Drop None values to keep logs concise
        return {k: v for k, v in d.items() if v is not None}


class BaseMigrationLogger(abc.ABC):
    """Interface for migration audit logging.
    
    This interface decouples the MigrationManager from the persistence 
    strategy, enabling future SIEM or cloud loggers.
    """
    
    @abc.abstractmethod
    def log(self, event: MigrationAuditEvent) -> None:
        """Publish a MigrationAuditEvent to the audit trail."""
        pass


import threading

class FileMigrationLogger(BaseMigrationLogger):
    """File-backed, append-only JSON Lines audit logger."""
    
    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.Lock()
        
    def log(self, event: MigrationAuditEvent) -> None:
        """Appends the event to the log file immediately."""
        try:
            # Ensure the directory exists
            self.path.parent.mkdir(parents=True, exist_ok=True)
            
            payload = event.to_dict()
            line = json.dumps(payload, ensure_ascii=False) + "\n"
            
            # Forensic Guarantee: Strictly open in append mode ("a").
            # The file is never rewritten, read, sorted, or truncated.
            with self._lock:
                with open(self.path, "a", encoding="utf-8") as f:
                    f.write(line)
                    # Flush and fsync are unnecessary for every line unless we expect 
                    # kernel crashes. Standard file flush on close is usually sufficient, 
                    # but to be extremely rigorous:
                    f.flush()
        except Exception as e:
            # Audit log failures must NOT crash the MigrationManager loop, 
            # but they should be reported in the general application logs.
            logger.error(
                "CRITICAL: Failed to write to migration audit log. Event lost: %s | Error: %s",
                event.event_type.value, e
            )
