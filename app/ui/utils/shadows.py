"""High-performance cached shadow rendering for frameless popups.

Replaces ``QGraphicsDropShadowEffect`` — which re-blurs the entire widget tree
into a CPU proxy pixmap on *every* child ``update()`` — with a 9-patch cached
shadow that is generated exactly **once** per (elevation, DPR, theme) and then
drawn as simple pixmap blits during ``paintEvent``.

Architecture
~~~~~~~~~~~~
::

    ShadowManager          – lazy, DPR-aware cache of 9-patch shadow pixmaps.
    ShadowContainerWidget  – generic wrapper that paints the cached shadow
                             around any child widget.

Usage::

    from app.ui.utils.shadows import ShadowContainerWidget

    container = ShadowContainerWidget(content_widget, elevation="lg")
    # That's it.  The shadow is painted automatically.

The cache is invalidated lazily: callers pass their current theme parameters
each time they request a shadow, and a new shadow is generated only if the
cache key has changed.  This means theme switches "just work" without an
explicit invalidation signal.
"""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass
from enum import Enum

from PySide6.QtCore import QPoint, QRect, QRectF, QSize, Qt
from PySide6.QtGui import (
    QColor,
    QImage,
    QPainter,
    QPainterPath,
    QPixmap,
)
from PySide6.QtWidgets import (
    QGraphicsDropShadowEffect,
    QGraphicsScene,
    QVBoxLayout,
    QWidget,
)

from app.ui.themes.theme_manager import current_theme

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Elevation enum — the public API for requesting a shadow level
# ---------------------------------------------------------------------------

_ELEVATION_ATTR = {
    "none": "none",
    "sm": "sm",
    "md": "md",
    "lg": "lg",
    "xl": "overlay",   # XL maps to the "overlay" token in the theme
}


# ---------------------------------------------------------------------------
# 9-patch data structure
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class _NinePatch:
    """Pre-rendered shadow sliced into 9 reusable pixmaps.

    Layout::

        TL  T  TR
        L   .  R
        BL  B  BR

    The center is not stored — it is always transparent (the content widget
    paints its own background there).
    """
    top_left: QPixmap
    top: QPixmap
    top_right: QPixmap
    left: QPixmap
    right: QPixmap
    bottom_left: QPixmap
    bottom: QPixmap
    bottom_right: QPixmap
    margin: int          # shadow margin (padding around the content area)


# ---------------------------------------------------------------------------
# ShadowManager — lazy, DPR-aware cache
# ---------------------------------------------------------------------------

class ShadowManager:
    """Thread-safe, lazy cache of 9-patch shadow pixmaps.

    Cache key: ``(blur, y_offset, alpha, color_rgba, border_radius, dpr)``

    Generation uses an off-screen ``QGraphicsScene`` +
    ``QGraphicsDropShadowEffect`` exactly *once* per unique key.  The result
    is sliced into 9 pixmap tiles that can be drawn with zero CPU cost during
    ``paintEvent``.
    """

    _instance: ShadowManager | None = None
    _lock: threading.RLock = threading.RLock()
    _cache: dict[tuple, _NinePatch]

    def __new__(cls) -> ShadowManager:
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._cache = {}
            return cls._instance

    def get(
        self,
        blur: int,
        y_offset: int,
        alpha: int,
        color: QColor,
        border_radius: int,
        dpr: float,
    ) -> _NinePatch:
        """Return the cached 9-patch for the given parameters, generating on miss."""
        key = (blur, y_offset, alpha, color.rgba(), border_radius, round(dpr * 100))
        with self._lock:
            if key not in self._cache:
                self._cache[key] = self._generate(
                    blur, y_offset, alpha, color, border_radius, dpr,
                )
            return self._cache[key]

    def invalidate(self) -> None:
        """Clear all cached shadows (e.g. after a theme change)."""
        with self._lock:
            self._cache.clear()

    @staticmethod
    def _generate(
        blur: int,
        y_offset: int,
        alpha: int,
        color: QColor,
        border_radius: int,
        dpr: float,
    ) -> _NinePatch:
        """Generate a shadow pixmap and slice it into 9-patch tiles."""
        margin = blur + abs(y_offset)

        # The source rect must be large enough that the center area is bigger
        # than 2 × margin so there's unambiguous center content to slice from.
        src_w = margin * 4
        src_h = margin * 4
        full_w = src_w + 2 * margin
        full_h = src_h + 2 * margin

        # Render at DPR resolution.
        pw = int(full_w * dpr)
        ph = int(full_h * dpr)

        # Create a high-DPI image with a rounded rect and blur it.
        img = QImage(pw, ph, QImage.Format.Format_ARGB32_Premultiplied)
        img.setDevicePixelRatio(dpr)
        img.fill(Qt.GlobalColor.transparent)

        # Draw a filled rounded rect as the shadow source shape.
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        shadow_color = QColor(color)
        shadow_color.setAlpha(alpha)

        # The rect is inset by `margin` so the blur has room to expand.
        src_rect = QRectF(margin, margin, src_w, src_h)
        path = QPainterPath()
        path.addRoundedRect(src_rect, border_radius, border_radius)
        p.fillPath(path, shadow_color)
        p.end()

        # Apply Gaussian blur via QGraphicsScene + QGraphicsDropShadowEffect.
        scene = QGraphicsScene()
        pixmap_item = scene.addPixmap(QPixmap.fromImage(img))
        pixmap_item.setPos(0, 0)

        effect = QGraphicsDropShadowEffect()
        effect.setBlurRadius(blur)
        effect.setXOffset(0)
        effect.setYOffset(y_offset)
        effect.setColor(shadow_color)
        pixmap_item.setGraphicsEffect(effect)

        # Render the scene to a final image.
        result = QImage(pw, ph, QImage.Format.Format_ARGB32_Premultiplied)
        result.setDevicePixelRatio(dpr)
        result.fill(Qt.GlobalColor.transparent)
        rp = QPainter(result)
        scene.render(rp, QRectF(0, 0, full_w, full_h), QRectF(0, 0, full_w, full_h))
        rp.end()

        # Clean up the scene.
        scene.clear()

        full_pixmap = QPixmap.fromImage(result)

        # Slice into 9 tiles.  Corner size = margin × margin.
        m = margin
        def _crop(x: int, y: int, w: int, h: int) -> QPixmap:
            return full_pixmap.copy(
                int(x * dpr), int(y * dpr),
                int(w * dpr), int(h * dpr),
            )

        center_w = full_w - 2 * m
        center_h = full_h - 2 * m

        return _NinePatch(
            top_left=_crop(0, 0, m, m),
            top=_crop(m, 0, center_w, m),
            top_right=_crop(m + center_w, 0, m, m),
            left=_crop(0, m, m, center_h),
            right=_crop(m + center_w, m, m, center_h),
            bottom_left=_crop(0, m + center_h, m, m),
            bottom=_crop(m, m + center_h, center_w, m),
            bottom_right=_crop(m + center_w, m + center_h, m, m),
            margin=m,
        )


def _shadow_color_for_theme() -> QColor:
    """Return the appropriate shadow base color for the active theme."""
    t = current_theme()
    if t.is_dark:
        return QColor(0, 0, 0)
    return QColor(16, 24, 40)


# ---------------------------------------------------------------------------
# ShadowContainerWidget — reusable popup host with cached shadow
# ---------------------------------------------------------------------------

class ShadowContainerWidget(QWidget):
    """Generic wrapper that paints a cached 9-patch shadow around any child.

    Usage::

        container = ShadowContainerWidget(my_popup_content, elevation="lg")

    The child widget is placed inside a ``QVBoxLayout`` with margins equal
    to the shadow extent, so the shadow never overlaps the content.

    Supports elevations: ``"none"``, ``"sm"``, ``"md"``, ``"lg"``, ``"xl"``.
    """

    def __init__(
        self,
        content: QWidget,
        elevation: str = "lg",
        border_radius: int = 0,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self._elevation = elevation
        self._border_radius = border_radius
        self._shadow_patch: _NinePatch | None = None
        self._last_cache_key: tuple | None = None

        layout = QVBoxLayout(self)
        layout.setSpacing(0)

        # Margins are set during the first paint (after we know DPR).
        self._content = content
        layout.addWidget(content)

        # Do an initial margin computation.
        self._update_shadow()

    def set_elevation(self, elevation: str) -> None:
        """Change the elevation level and repaint."""
        if elevation != self._elevation:
            self._elevation = elevation
            self._shadow_patch = None
            self._last_cache_key = None
            self._update_shadow()
            self.update()

    def _update_shadow(self) -> None:
        """(Re-)fetch or generate the cached shadow for the current parameters."""
        t = current_theme()
        attr = _ELEVATION_ATTR.get(self._elevation, "lg")
        blur, y_off, alpha = getattr(t.elevation, attr)

        if blur == 0 and alpha == 0:
            # "none" elevation — no shadow.
            self._shadow_patch = None
            self.layout().setContentsMargins(0, 0, 0, 0)
            return

        color = _shadow_color_for_theme()
        if t.is_dark:
            alpha = min(255, alpha * 3)

        dpr = self.devicePixelRatioF() if self.window() else 1.0
        br = self._border_radius or t.radius.md

        cache_key = (blur, y_off, alpha, color.rgba(), br, round(dpr * 100))
        if cache_key == self._last_cache_key and self._shadow_patch is not None:
            return  # Already up to date.

        mgr = ShadowManager()
        self._shadow_patch = mgr.get(blur, y_off, alpha, color, br, dpr)
        self._last_cache_key = cache_key

        m = self._shadow_patch.margin
        # Extra bottom margin for y_offset.
        self.layout().setContentsMargins(m, m - y_off, m, m + y_off)

    def paintEvent(self, event) -> None:
        patch = self._shadow_patch
        if patch is None:
            return

        p = QPainter(self)
        m = patch.margin
        w = self.width()
        h = self.height()

        # Corners.
        p.drawPixmap(QRect(0, 0, m, m), patch.top_left)
        p.drawPixmap(QRect(w - m, 0, m, m), patch.top_right)
        p.drawPixmap(QRect(0, h - m, m, m), patch.bottom_left)
        p.drawPixmap(QRect(w - m, h - m, m, m), patch.bottom_right)

        # Edges (stretched to fill).
        p.drawPixmap(QRect(m, 0, w - 2 * m, m), patch.top)
        p.drawPixmap(QRect(m, h - m, w - 2 * m, m), patch.bottom)
        p.drawPixmap(QRect(0, m, m, h - 2 * m), patch.left)
        p.drawPixmap(QRect(w - m, m, m, h - 2 * m), patch.right)

        p.end()
