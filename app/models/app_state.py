"""Global application state models.

:class:`AppState` is the in-memory hub the application and views consult for the
current view, the active scan, and cached lists (recent scans, pinned folders,
favorites). :class:`WindowGeometry` captures window placement for restoration on
the next launch.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.models.history import ScanHistoryEntry
from app.models.scan_session import ScanSession


@dataclass
class WindowGeometry:
    """Saved window position and size for restoration on startup."""

    x: int
    y: int
    width: int
    height: int
    maximized: bool = False


@dataclass
class AppState:
    """Global, in-memory application state.

    This is not persisted directly; durable pieces are saved through the config
    and history services. It is the single object views read to learn "what is
    the app doing right now".
    """

    current_view: str = "dashboard"
    active_scan: ScanSession | None = None
    recent_scans: list[ScanHistoryEntry] = field(default_factory=list)
    pinned_folders: list[str] = field(default_factory=list)
    favorites: list[str] = field(default_factory=list)
    window_geometry: WindowGeometry | None = None
