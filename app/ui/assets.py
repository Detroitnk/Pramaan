"""UI asset initialization, validation, and startup health reporting.

:class:`AssetManager` is the single entry point called from
:meth:`~app.application.FolderHashApp.run` to prepare all UI resources before
the main window is created.  It coordinates three sub-systems:

* :class:`~app.ui.fonts.FontManager` — font registration.
* The icon system in :mod:`app.ui.icons` — which self-initializes its cache.
* :class:`AssetValidator` — startup health check.

The manager itself never loads fonts, renders icons, or applies themes — it
only *coordinates*.  This keeps each sub-system independently testable and
replaceable.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

from app.platform.resources import asset_path

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Asset Validator
# ---------------------------------------------------------------------------

@dataclass
class AssetReport:
    """Result of :meth:`AssetValidator.validate`."""

    fonts_ok: bool = False
    icons_ok: bool = False
    icon_pack: str = ""
    svg_count: int = 0
    font_families: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ready(self) -> bool:
        """``True`` when all critical asset groups are healthy."""
        return self.fonts_ok and self.icons_ok


class AssetValidator:
    """Verify that required UI asset directories and files are present.

    Produces an :class:`AssetReport` and logs a human-readable startup health
    block.  The validator never *fixes* anything — it only reports.
    """

    def validate(
        self,
        fonts_dir: Path,
        icons_dir: Path,
        icon_pack: str,
        registered_families: list[str],
    ) -> AssetReport:
        """Run all checks and return a consolidated report."""
        report = AssetReport()
        report.icon_pack = icon_pack

        # -- Fonts ------------------------------------------------------------
        report.font_families = list(registered_families)
        report.fonts_ok = fonts_dir.is_dir() and len(registered_families) > 0
        if not fonts_dir.is_dir():
            report.warnings.append(f"Font directory missing: {fonts_dir}")
        if not registered_families:
            report.warnings.append("No bundled fonts were registered")

        # -- Icons ------------------------------------------------------------
        pack_dir = icons_dir / icon_pack / "icons"
        if pack_dir.is_dir():
            report.svg_count = sum(1 for f in pack_dir.iterdir() if f.suffix == ".svg")
            report.icons_ok = report.svg_count > 0
        else:
            report.warnings.append(f"Icon pack directory missing: {pack_dir}")

        self._log_report(report)
        return report

    @staticmethod
    def _log_report(report: AssetReport) -> None:
        """Emit a clean, structured startup health block."""
        status = "READY" if report.ready else "DEGRADED"
        font_lines = "\n".join(f"  ✓ {f}" for f in report.font_families) or "  (none)"

        warning_block = ""
        if report.warnings:
            warning_block = "\n  Warnings:\n" + "\n".join(
                f"    ⚠ {w}" for w in report.warnings
            )

        logger.info(
            "\n"
            "  ╔══════════════════════════════════════╗\n"
            "  ║       UI Asset Health Report         ║\n"
            "  ╠══════════════════════════════════════╣\n"
            "  ║  Icon Pack   : %-20s ║\n"
            "  ║  SVG Count   : %-20d ║\n"
            "  ║  Status      : %-20s ║\n"
            "  ╚══════════════════════════════════════╝\n"
            "  Fonts:\n"
            "%s%s",
            report.icon_pack,
            report.svg_count,
            status,
            font_lines,
            warning_block,
        )


# ---------------------------------------------------------------------------
# Asset Manager (coordinator)
# ---------------------------------------------------------------------------

class AssetManager:
    """One-shot coordinator that initializes all UI asset sub-systems.

    Call :meth:`initialize` once during application startup, *after* creating
    the ``QApplication`` but *before* building any windows or applying themes.

    The manager stores no mutable state beyond the initial report — it is safe
    to discard after startup.
    """

    #: Default icon pack name.  Future packs can be added under
    #: ``assets/icons/<pack>/icons/`` and selected via configuration.
    DEFAULT_ICON_PACK: str = "lucide"

    def __init__(self, icon_pack: str | None = None) -> None:
        self._icon_pack = icon_pack or self.DEFAULT_ICON_PACK
        self._report: AssetReport | None = None

    @property
    def report(self) -> AssetReport | None:
        """The validation report produced during :meth:`initialize`."""
        return self._report

    def initialize(self) -> AssetReport:
        """Register fonts, configure the icon loader, and validate assets.

        Returns the :class:`AssetReport` for callers that need it (e.g.
        diagnostics).
        """
        fonts_dir = asset_path("fonts")
        icons_dir = asset_path("icons")

        # 1. Fonts
        from app.ui.fonts import FontManager

        font_mgr = FontManager(fonts_dir)
        font_mgr.register_all()

        # 2. Icons — inform the icon system about the active pack
        from app.ui.icons import configure_icon_pack

        configure_icon_pack(self._icon_pack, icons_dir)

        # 3. Validate
        validator = AssetValidator()
        self._report = validator.validate(
            fonts_dir=fonts_dir,
            icons_dir=icons_dir,
            icon_pack=self._icon_pack,
            registered_families=font_mgr.registered_families,
        )

        return self._report
