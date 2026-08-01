"""Service layer.

Services wrap the CLI engine with Desktop-specific orchestration: background
execution, progress callbacks marshaled to the UI thread, cancellation, and
configuration persistence. They depend only on the engine layer and never on
the UI (see ``.ai-docs/DESKTOP_ARCHITECTURE.md`` -- Service Layer).
"""

from __future__ import annotations

from app.services.event_bus import EventBus
from app.services.config_service import ConfigService
from app.services.scan_service import DesktopScanService
from app.services.export.facade import ExportFacade as ExportService
from app.services.session_cache_service import SessionCacheService
from app.services.export_history_service import ExportHistoryService

__all__ = [
    "EventBus",
    "ConfigService",
    "DesktopScanService",
    "ExportService",
    "SessionCacheService",
    "ExportHistoryService",
]
