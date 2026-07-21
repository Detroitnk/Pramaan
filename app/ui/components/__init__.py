"""Reusable UI components.

Widgets shared across views: the navigation sidebar, application toolbar, status
bar, algorithm picker, progress panel, and results data table. Components depend
only on the UI framework and theme tokens -- never on services -- so they stay
reusable and testable (see ``.ai-docs/DESKTOP_ARCHITECTURE.md`` -- components).
"""

from __future__ import annotations
