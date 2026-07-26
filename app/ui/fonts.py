"""Font registration and discovery for bundled typefaces.

Discovers ``.ttf`` / ``.otf`` font files shipped under ``assets/fonts/`` and
registers them with :class:`~PySide6.QtGui.QFontDatabase` so the QSS engine
can reference them by family name.  Registration happens once during startup
(via :class:`~app.ui.assets.AssetManager`) — after that the fonts are
available application-wide just like any installed system font.

Design decisions
~~~~~~~~~~~~~~~~
* **Segoe UI Variable** stays the preferred UI font (Windows-native, trusted).
  Inter is a bundled fallback for machines that lack Segoe.
* **JetBrains Mono** is registered exclusively for technical content: hash
  values, file paths, manifest logs, and monospace data cells.
* Failures are *logged*, never raised — the application must boot even if a
  font file is corrupted or missing.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)

#: Recognized font file extensions.
_FONT_EXTENSIONS: frozenset[str] = frozenset({".ttf", ".otf"})


@dataclass
class FontRegistration:
    """Result of registering a single font file."""

    path: Path
    family: str
    success: bool
    error: str = ""


class FontManager:
    """Discovers and registers bundled font files with Qt.

    Scans ``assets/fonts/<family>/`` directories, registering every ``.ttf``
    and ``.otf`` file found.  Results are stored for later reporting by the
    :class:`~app.ui.assets.AssetValidator`.

    Instantiate and call :meth:`register_all` once during startup.  The manager
    never imports widgets or touches the stylesheet — it is purely a font
    database helper.
    """

    def __init__(self, fonts_dir: Path) -> None:
        self._fonts_dir = fonts_dir
        self._registrations: list[FontRegistration] = []

    # -- Public API -----------------------------------------------------------

    @property
    def registrations(self) -> list[FontRegistration]:
        """All attempted registrations (for validation / logging)."""
        return list(self._registrations)

    @property
    def registered_families(self) -> list[str]:
        """Family names that were successfully registered."""
        seen: dict[str, None] = {}
        for r in self._registrations:
            if r.success and r.family not in seen:
                seen[r.family] = None
        return list(seen)

    def register_all(self) -> None:
        """Discover and register every bundled font file.

        Safe to call multiple times — Qt silently de-duplicates registrations.
        """
        if not self._fonts_dir.is_dir():
            logger.warning("Font directory does not exist: %s", self._fonts_dir)
            return

        for family_dir in sorted(self._fonts_dir.iterdir()):
            if not family_dir.is_dir():
                continue
            for font_file in sorted(family_dir.iterdir()):
                if font_file.suffix.lower() in _FONT_EXTENSIONS:
                    self._register_font(font_file)

        self._log_summary()

    # -- Internals ------------------------------------------------------------

    def _register_font(self, path: Path) -> None:
        """Register a single font file with QFontDatabase."""
        from PySide6.QtGui import QFontDatabase

        font_id = QFontDatabase.addApplicationFont(str(path))

        if font_id < 0:
            reg = FontRegistration(
                path=path, family=path.parent.name, success=False,
                error="QFontDatabase rejected the file",
            )
            self._registrations.append(reg)
            logger.warning("Font registration failed: %s", path.name)
            return

        families = QFontDatabase.applicationFontFamilies(font_id)
        family_name = families[0] if families else path.parent.name
        reg = FontRegistration(path=path, family=family_name, success=True)
        self._registrations.append(reg)
        logger.debug("Registered font: %s (%s)", path.name, family_name)

    def _log_summary(self) -> None:
        """Emit a concise summary of font registration results."""
        total = len(self._registrations)
        ok = sum(1 for r in self._registrations if r.success)
        failed = total - ok

        families = self.registered_families
        family_lines = "\n".join(f"  ✓ {f}" for f in families)

        logger.info(
            "Font registration complete\n"
            "  Total files : %d\n"
            "  Registered  : %d\n"
            "  Failed      : %d\n"
            "%s",
            total, ok, failed, family_lines,
        )
