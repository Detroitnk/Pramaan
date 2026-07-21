"""Fluent UI System Icons provider for Dialogs."""

import os
from enum import Enum
from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from app.ui.icons import _resolve

_ICONS_DIR = Path(__file__).parent.parent / "resources" / "icons" / "fluent"

class DialogIcons(str, Enum):
    """Semantic mappings for dialog icons to their Fluent UI filenames (without .svg)."""
    EXPORT = "arrow_download"
    VERIFY = "shield_checkmark"
    RESULTS = "search"
    NEW_SCAN = "arrow_sync"
    WARNING = "warning"
    ERROR = "error_circle"
    SUCCESS = "checkmark_circle"
    FOLDER = "folder"
    COPY = "copy"
    STAT_FILES = "document"
    STAT_ALGO = "number_symbol"
    STAT_PROCESSED = "database"

def _load_svg(name: str, color: str) -> str:
    """Load an SVG from disk and inject the specified color."""
    path = _ICONS_DIR / f"{name}.svg"
    if not path.exists():
        # Fallback to an empty SVG if the file is missing
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"></svg>'
    
    with open(path, "r", encoding="utf-8") as f:
        svg_content = f.read()
        
    # Fluent UI icons typically use fill="#212121" by default in their SVG paths.
    # We replace it with the resolved theme color.
    return svg_content.replace('fill="#212121"', f'fill="{color}"')

def make_fluent_icon(icon: DialogIcons | str, tone: str = "primary", size: int = 24) -> QIcon:
    """Render a Fluent SVG icon to a QIcon.
    
    Args:
        icon: The semantic DialogIcons enum value or direct string filename.
        tone: The semantic tone to use for the icon color.
        size: The pixel size to render.
    """
    name = icon.value if isinstance(icon, DialogIcons) else icon
    color = _resolve(tone)
    svg = _load_svg(name, color)
    
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return QIcon(pixmap)

def make_fluent_pixmap(icon: DialogIcons | str, tone: str = "primary", size: int = 24) -> QPixmap:
    """Render a Fluent SVG icon to a QPixmap."""
    return make_fluent_icon(icon, tone, size).pixmap(size, size)
