"""Desktop-specific data models.

These models wrap or complement the CLI engine's data structures
(``folderhash.models``) with Desktop concerns: session lifecycle, progress
events, history, and window/application state.
"""

from __future__ import annotations

from app.models.progress import ProgressEvent
from app.models.scan_session import ScanSession, ScanSessionStatus
from app.models.history import ScanHistoryEntry
from app.models.app_state import AppState, WindowGeometry

__all__ = [
    "ProgressEvent",
    "ScanSession",
    "ScanSessionStatus",
    "ScanHistoryEntry",
    "AppState",
    "WindowGeometry",
]
