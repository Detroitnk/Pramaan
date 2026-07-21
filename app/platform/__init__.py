"""Platform integration layer.

Isolates OS-specific behavior (data directories, native dialogs, DPI awareness,
tray, notifications) so it never leaks into services or the engine. Modules here
degrade gracefully on non-Windows hosts to keep development possible on any OS
(see ``.ai-docs/DESKTOP_ARCHITECTURE.md`` -- Platform Layer).
"""

from __future__ import annotations
