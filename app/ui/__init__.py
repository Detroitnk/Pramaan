"""User-interface layer (PySide6).

Contains the main window, feature views, reusable components, dialogs, and
themes. UI code depends on the service and platform layers but never the other
way around (see ``.ai-docs/DEVELOPMENT_GUIDELINES.md`` -- Layer Dependency
Rules). All long-running work is delegated to services on worker threads; the
UI thread only ever renders and handles input.
"""

from __future__ import annotations
