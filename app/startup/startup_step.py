"""Data models for startup orchestration."""

from dataclasses import dataclass

@dataclass
class StartupStep:
    """Metadata representing a single phase in the startup sequence.
    
    In Phase 3B, this is metadata only. Callbacks will be introduced in Phase 3C.
    """
    name: str
    description: str
    weight: int = 1
