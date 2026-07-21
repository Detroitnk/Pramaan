"""Vector icon set with theme-aware tinting.

A consistent, modern outline icon language (Lucide/Phosphor style): a 24px grid,
uniform 1.75px stroke, rounded caps and joins. Icons are embedded as SVG and
rendered to a :class:`QIcon` via :class:`~PySide6.QtSvg.QSvgRenderer`, so they
stay crisp at every DPI and recolor for free.

Icons are drawn in one of the current theme's tones (``primary`` / ``muted`` /
``accent`` / ``on_accent``). The theme manager calls :func:`set_palette` when a
theme is applied; because that happens before the window is built, icons created
during construction pick up the right colors automatically.
"""

from __future__ import annotations

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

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


def icon_svg(name: str, color: str) -> str:
    """Return the full SVG markup for ``name`` stroked in ``color``."""
    body = _ICON_BODIES.get(name, "")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="{_STROKE}" '
        f'stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    )


def make_icon(name: str, tone: str = "primary", size: int = 24) -> QIcon:
    """Render an embedded SVG icon to a :class:`QIcon`.

    Args:
        name: Icon key (see :data:`_ICON_BODIES`). Unknown names yield an empty
            but valid icon rather than raising.
        tone: A palette tone (``"primary"``/``"muted"``/``"accent"``/
            ``"on_accent"``) or a literal ``"#rrggbb"`` color.
        size: Pixel size to rasterize at.
    """
    svg = icon_svg(name, _resolve(tone))
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return QIcon(pixmap)


def make_pixmap(name: str, tone: str = "primary", size: int = 24) -> QPixmap:
    """Render an embedded SVG icon to a :class:`QPixmap` (for QLabel icons)."""
    return make_icon(name, tone, size).pixmap(size, size)
