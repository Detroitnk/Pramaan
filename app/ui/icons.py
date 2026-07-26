"""Vector icon set with theme-aware tinting and two-layer caching.

A consistent, modern outline icon language (Lucide/Phosphor style): a 24px grid,
uniform 1.75px stroke, rounded caps and joins. Icons are embedded as SVG and
rendered to a :class:`QIcon` via :class:`~PySide6.QtSvg.QSvgRenderer`, so they
stay crisp at every DPI and recolor for free.

Icons are drawn in one of the current theme's tones (``primary`` / ``muted`` /
``accent`` / ``on_accent``). The theme manager calls :func:`set_palette` when a
theme is applied; because that happens before the window is built, icons created
during construction pick up the right colors automatically.

Two-layer caching
~~~~~~~~~~~~~~~~~
* **Layer 1 – SVG string cache**: raw SVG XML loaded from disk, keyed by
  ``(pack, icon_name)``.  Eliminates repeated disk I/O.
* **Layer 2 – QIcon cache**: fully rendered icons, keyed by
  ``(pack, icon_name, color, size, device_pixel_ratio)``.  Eliminates
  repeated SVG parsing, recoloring, and rasterization.

Icon resolution order
~~~~~~~~~~~~~~~~~~~~~
1. Disk SVG from ``assets/icons/<pack>/icons/<name>.svg``
2. Legacy embedded ``_ICON_BODIES`` dictionary (backward compat)
3. Empty (but valid) SVG — never raises on unknown names.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

logger = logging.getLogger(__name__)

#: Stroke width on the 24px grid -- slightly bolder than hairline for presence.
_STROKE: float = 1.75

#: Active tonal palette; updated by :func:`set_palette` on theme change.
_PALETTE: dict[str, str] = {
    "primary": "#5b6470",
    "muted": "#9aa2ad",
    "accent": "#4f6bed",
    "on_accent": "#ffffff",
    "status_success": "#16a34a",
    "status_warning": "#d97706",
    "status_error": "#dc2626",
    "status_info": "#2563eb",
}


def set_palette(
    primary: str, 
    muted: str, 
    accent: str, 
    on_accent: str,
    status_success: str = "#16a34a",
    status_warning: str = "#d97706",
    status_error: str = "#dc2626",
    status_info: str = "#2563eb"
) -> None:
    """Update the tonal palette used to tint icons (called on theme apply)."""
    _PALETTE.update(
        primary=primary, 
        muted=muted, 
        accent=accent, 
        on_accent=on_accent,
        status_success=status_success,
        status_warning=status_warning,
        status_error=status_error,
        status_info=status_info
    )


def _resolve(tone: str) -> str:
    """Map a tone name (or a literal hex) to a color string."""
    if tone.startswith("#"):
        return tone
    return _PALETTE.get(tone, _PALETTE["primary"])


# ---------------------------------------------------------------------------
# Legacy embedded path data (backward compatibility — DO NOT REMOVE)
# ---------------------------------------------------------------------------

# Lucide/Phosphor-style path data: the inner markup of a 24x24 stroked icon.
_ICON_BODIES: dict[str, str] = {
    "home": '<path d="M4 11.5 12 4.5l8 7"/><path d="M6 10.5V19a1 1 0 0 0 1 1h3v-5h4v5h3a1 1 0 0 0 1-1v-8.5"/>',
    "folder-scan": '<path d="M3 8a2 2 0 0 1 2-2h4l2 2h5a2 2 0 0 1 2 2v1.5"/>'
    '<circle cx="12" cy="15" r="3.2"/><path d="m20.5 20.5-2.1-2.1"/>',
    "shield-check": '<path d="M12 3.5 19 6.2v5.3c0 4.3-3 7.4-7 8.9-4-1.5-7-4.6-7-8.9V6.2z"/>'
    '<path d="m9 12 2 2 4-4"/>',
    "file-text": '<path d="M6.5 3h7l4 4v13a1 1 0 0 1-1 1h-10a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1z"/>'
    '<path d="M13 3v4h4"/><path d="M9 13h6M9 16.5h6M9 9.5h2"/>',
    "download": '<path d="M12 4v10"/><path d="m8 10.5 4 4 4-4"/><path d="M5 19.5h14"/>',
    "copy": '<rect x="9" y="9" width="11.5" height="11.5" rx="2.5"/>'
    '<path d="M5.5 15A2 2 0 0 1 3.5 13V5.5a2 2 0 0 1 2-2H13a2 2 0 0 1 2 2"/>',
    "settings": '<circle cx="12" cy="12" r="3"/>'
    '<path d="M12 3.5v2M12 18.5v2M4.7 7.5l1.7 1M17.6 15.5l1.7 1M4.7 16.5l1.7-1M17.6 8.5l1.7-1M3.5 12h2M18.5 12h2"/>',
    "clock": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7v5.2l3.3 2"/>',
    "pin": '<path d="M12 17.5V21"/><path d="M8.5 3.5h7l-1 6 2.5 2.5h-10L9.5 9.5z"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="m20.5 20.5-4-4"/>',
    "hash": '<path d="M5 9.5h14M4.5 14.5h14M10 4l-1.5 16M15.5 4 14 20"/>',
    "folder": '<path d="M3 7.5a2 2 0 0 1 2-2h4l2 2h6a2 2 0 0 1 2 2v6.5a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    "folder-open": '<path d="M4 8V6.5a2 2 0 0 1 2-2h3.5l2 2H18a2 2 0 0 1 2 2V9"/>'
    '<path d="m3.2 10.5 1.4 7A2 2 0 0 0 6.6 19h10.8a2 2 0 0 0 2-1.5l1.4-7a1 1 0 0 0-1-1.5H4.2a1 1 0 0 0-1 1.5z"/>',
    "play": '<path d="M7 5.5 18 12 7 18.5z"/>',
    "pause": '<rect x="7" y="5.5" width="3.5" height="13" rx="1.2"/><rect x="13.5" y="5.5" width="3.5" height="13" rx="1.2"/>',
    "x": '<path d="M6 6l12 12M18 6 6 18"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "check": '<path d="m5 12.5 4.5 4.5L19 7"/>',
    "check-circle": '<circle cx="12" cy="12" r="8.5"/><path d="m8.2 12.2 2.4 2.4 5-5"/>',
    "alert-triangle": '<path d="M12 4 3 19.5h18z"/><path d="M12 10v4.5M12 17.5h.01"/>',
    "info": '<circle cx="12" cy="12" r="8.5"/><path d="M12 11.2v4.8M12 8.2h.01"/>',
    "activity": '<path d="M3 12h4l2.5 7 5-14 2.5 7H21"/>',
    "hard-drive": '<rect x="3" y="12.5" width="18" height="6" rx="2"/>'
    '<path d="M5.5 12.5 8 5.5a2 2 0 0 1 1.9-1.3h4.2A2 2 0 0 1 16 5.5l2.5 7"/>'
    '<path d="M7 15.5h.01M11 15.5h4"/>',
    "cpu": '<rect x="6.5" y="6.5" width="11" height="11" rx="2.5"/>'
    '<rect x="10" y="10" width="4" height="4" rx="1"/>'
    '<path d="M9.5 3v2M14.5 3v2M9.5 19v2M14.5 19v2M3 9.5h2M3 14.5h2M19 9.5h2M19 14.5h2"/>',
    "chevron-right": '<path d="m9.5 6 6 6-6 6"/>',
    "arrow-right": '<path d="M4.5 12h15M13 5.5l6.5 6.5-6.5 6.5"/>',
    "shield": '<path d="M12 3.5 19 6.2v5.3c0 4.3-3 7.4-7 8.9-4-1.5-7-4.6-7-8.9V6.2z"/>',
    "database": '<ellipse cx="12" cy="6" rx="7.5" ry="3"/>'
    '<path d="M4.5 6v6c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3V6"/>'
    '<path d="M4.5 12v6c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-6"/>',
}


# ---------------------------------------------------------------------------
# Icon pack configuration
# ---------------------------------------------------------------------------

#: Active icon pack name (e.g. ``"lucide"``).
_ACTIVE_PACK: str = ""

#: Root icons directory (``assets/icons/``).
_ICONS_ROOT: Path | None = None

#: Regex to replace ``stroke="currentColor"`` in Lucide SVGs.
_RE_STROKE_COLOR = re.compile(r'stroke="currentColor"')

#: Regex to normalize stroke width in Lucide SVGs to match legacy style.
_RE_STROKE_WIDTH = re.compile(r'stroke-width="[^"]*"')


def configure_icon_pack(pack: str, icons_root: Path) -> None:
    """Set the active icon pack and base directory.

    Called by :class:`~app.ui.assets.AssetManager` during startup.
    """
    global _ACTIVE_PACK, _ICONS_ROOT  # noqa: PLW0603
    _ACTIVE_PACK = pack
    _ICONS_ROOT = icons_root
    logger.debug("Icon pack configured: %s (root: %s)", pack, icons_root)


# ---------------------------------------------------------------------------
# Two-layer icon cache
# ---------------------------------------------------------------------------

class IconCache:
    """Two-layer cache: raw SVG strings and rendered QIcons.

    Eliminates repeated disk reads, string manipulation, SVG parsing, and
    rasterization.  The cache is never explicitly invalidated on theme change
    because the resolved color is part of the QIcon cache key — a palette
    change naturally produces cache misses for the new colors while stale
    entries are simply unused.

    Thread safety: the icon system is only called from the Qt UI thread, so
    no locking is required.
    """

    def __init__(self) -> None:
        #: Layer 1: raw SVG content from disk.  Key = (pack, name).
        self._svg_strings: dict[tuple[str, str], str] = {}
        #: Layer 2: rendered QIcons.  Key = (pack, name, color, size, dpr).
        self._icons: dict[tuple[str, str, str, int, int], QIcon] = {}
        #: Diagnostic counters.
        self._hits: int = 0
        self._misses: int = 0

    # -- Layer 1: SVG strings ------------------------------------------------

    def get_svg(self, pack: str, name: str) -> str | None:
        """Return cached SVG string or ``None``."""
        return self._svg_strings.get((pack, name))

    def put_svg(self, pack: str, name: str, svg: str) -> None:
        """Store a raw SVG string."""
        self._svg_strings[(pack, name)] = svg

    # -- Layer 2: rendered QIcons --------------------------------------------

    def get_icon(
        self, pack: str, name: str, color: str, size: int, dpr: int,
    ) -> QIcon | None:
        """Return cached QIcon or ``None``."""
        icon = self._icons.get((pack, name, color, size, dpr))
        if icon is not None:
            self._hits += 1
        return icon

    def put_icon(
        self, pack: str, name: str, color: str, size: int, dpr: int,
        icon: QIcon,
    ) -> None:
        """Store a rendered QIcon."""
        self._misses += 1
        self._icons[(pack, name, color, size, dpr)] = icon

    # -- Diagnostics ---------------------------------------------------------

    @property
    def stats(self) -> dict[str, int]:
        """Cache hit/miss statistics."""
        return {
            "svg_cached": len(self._svg_strings),
            "icons_cached": len(self._icons),
            "hits": self._hits,
            "misses": self._misses,
        }


#: Module-level singleton cache instance.
_cache = IconCache()


def get_cache() -> IconCache:
    """Return the global icon cache (for diagnostics / testing)."""
    return _cache


# ---------------------------------------------------------------------------
# SVG resolution pipeline
# ---------------------------------------------------------------------------

def _load_svg_from_disk(pack: str, name: str) -> str | None:
    """Try to load ``<icons_root>/<pack>/icons/<name>.svg`` from disk.

    Returns the raw SVG content or ``None`` if the file doesn't exist.
    Uses Layer 1 of the cache to avoid repeated reads.
    """
    cached = _cache.get_svg(pack, name)
    if cached is not None:
        return cached

    if _ICONS_ROOT is None:
        return None

    svg_path = _ICONS_ROOT / pack / "icons" / f"{name}.svg"
    if not svg_path.is_file():
        return None

    try:
        svg_text = svg_path.read_text(encoding="utf-8")
    except OSError:
        logger.warning("Failed to read icon SVG: %s", svg_path)
        return None

    _cache.put_svg(pack, name, svg_text)
    return svg_text


def _colorize_disk_svg(raw_svg: str, color: str) -> str:
    """Replace ``stroke="currentColor"`` and normalize stroke width."""
    result = _RE_STROKE_COLOR.sub(f'stroke="{color}"', raw_svg)
    result = _RE_STROKE_WIDTH.sub(f'stroke-width="{_STROKE}"', result)
    return result


def _build_legacy_svg(name: str, color: str) -> str:
    """Build an SVG from the embedded ``_ICON_BODIES`` dictionary."""
    body = _ICON_BODIES.get(name, "")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="{_STROKE}" '
        f'stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    )


def icon_svg(name: str, color: str) -> str:
    """Return the full SVG markup for ``name`` stroked in ``color``.

    Resolution order:
    1. Disk SVG from the active icon pack (cached in Layer 1).
    2. Legacy ``_ICON_BODIES`` dictionary.
    3. Empty SVG wrapper (never raises).
    """
    # 1. Try disk pack
    if _ACTIVE_PACK:
        raw = _load_svg_from_disk(_ACTIVE_PACK, name)
        if raw is not None:
            return _colorize_disk_svg(raw, color)

    # 2. Legacy fallback
    return _build_legacy_svg(name, color)


# ---------------------------------------------------------------------------
# Public API (unchanged signatures)
# ---------------------------------------------------------------------------

def _current_dpr() -> int:
    """Return the integer device-pixel-ratio of the primary screen.

    Falls back to 1 if no QApplication exists (e.g. headless tests).
    """
    try:
        from PySide6.QtWidgets import QApplication

        app = QApplication.instance()
        if app is not None:
            screen = app.primaryScreen()
            if screen is not None:
                return int(screen.devicePixelRatio())
    except Exception:  # noqa: BLE001
        pass
    return 1


def make_icon(name: str, tone: str = "primary", size: int = 24) -> QIcon:
    """Render an embedded SVG icon to a :class:`QIcon`.

    Args:
        name: Icon key (see :data:`_ICON_BODIES` or a Lucide SVG filename).
            Unknown names yield an empty but valid icon rather than raising.
        tone: A palette tone (``"primary"``/``"muted"``/``"accent"``/
            ``"on_accent"``) or a literal ``"#rrggbb"`` color.
        size: Pixel size to rasterize at.
    """
    color = _resolve(tone)
    pack = _ACTIVE_PACK
    dpr = _current_dpr()

    # Check Layer 2 cache
    cached = _cache.get_icon(pack, name, color, size, dpr)
    if cached is not None:
        return cached

    # Cache miss — resolve SVG, render, and cache
    svg = icon_svg(name, color)
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))

    render_size = size * dpr
    pixmap = QPixmap(render_size, render_size)
    pixmap.fill(Qt.GlobalColor.transparent)
    pixmap.setDevicePixelRatio(dpr)
    painter = QPainter(pixmap)
    renderer.render(painter, QRectF(0, 0, render_size, render_size))
    painter.end()

    icon = QIcon(pixmap)
    _cache.put_icon(pack, name, color, size, dpr, icon)
    return icon


def make_pixmap(name: str, tone: str = "primary", size: int = 24) -> QPixmap:
    """Render an embedded SVG icon to a :class:`QPixmap` (for QLabel icons)."""
    return make_icon(name, tone, size).pixmap(size, size)
