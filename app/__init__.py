"""FolderHash Desktop application package.

The Desktop application is a presentation layer over the ``folderhash`` CLI
engine. It reuses the engine's scanning, hashing, exporting, and verification
logic without reimplementing any of it (see ``.ai-docs/DESKTOP_ARCHITECTURE.md``).

Layer overview:
    app.models    -- Desktop-specific data models
    app.services  -- Business logic wrapping the CLI engine
    app.ui        -- User interface (PySide6)
    app.platform  -- OS-specific integration
    app.utils     -- Cross-cutting helpers
"""

from __future__ import annotations
