"""A stat card with semantic variant coloring.

Supports two sizes:

* ``"compact"`` (default) — 64 px tall, dense layout for inline metric rows
  (e.g. :class:`CompletionHub`).
* ``"hero"`` — taller card with generous padding, a tinted icon background
  circle, and prominent value typography for dashboard-level KPIs.

Both sizes use design-system tokens exclusively (no magic numbers).
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.ui.icons import make_pixmap
from app.ui.themes.theme_manager import current_theme


# ---------------------------------------------------------------------------
# Icon background helper (hero mode only)
# ---------------------------------------------------------------------------

class _IconCircle(QWidget):
    """A tinted circle behind an icon — subtle visual anchor for hero cards."""

    def __init__(
        self,
        pixmap: QPixmap,
        bg_color: str,
        diameter: int = 40,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._pixmap = pixmap
        self._bg = QColor(bg_color)
        self._diameter = diameter
        self.setFixedSize(diameter, diameter)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Tinted circle
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self._bg)
        painter.drawEllipse(0, 0, self._diameter, self._diameter)

        # Center the icon
        x = (self._diameter - self._pixmap.width()) // 2
        y = (self._diameter - self._pixmap.height()) // 2
        painter.drawPixmap(x, y, self._pixmap)
        painter.end()


# ---------------------------------------------------------------------------
# StatCard
# ---------------------------------------------------------------------------

class StatCard(QFrame):
    """A stat card with semantic variant coloring.

    Parameters
    ----------
    title : str
        The caption label (e.g. "Files Hashed").
    value : str
        The metric value (e.g. "1,234").
    icon_name : str | QPixmap | None
        Lucide icon name or a pre-rendered QPixmap.
    size : str
        ``"compact"`` (64 px, dense) or ``"hero"`` (taller, spacious).
    variant : str
        ``"default"`` | ``"success"`` | ``"warning"`` | ``"error"`` |
        ``"info"`` | ``"accent"``.
    """

    def __init__(
        self,
        title: str,
        value: str,
        icon_name: str | QPixmap | None = None,
        preferred_font_size: int = 17,
        minimum_font_size: int = 12,
        safety_padding: int = 4,
        accessible_name: str | None = None,
        variant: str = "default",
        size: str = "compact",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._preferred_font_size = preferred_font_size
        self._minimum_font_size = minimum_font_size
        self._safety_padding = safety_padding
        self._applied_font_size: int | None = None
        self._size = size

        t = current_theme()
        self.setProperty("role", "card")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        # Accessibility
        self.setAccessibleName(accessible_name or f"{title} card")
        self.setAccessibleDescription(f"{title}: {value}")

        # Map variant to icon tone
        tone = variant if variant != "default" else "muted"

        # -- Resolve icon pixmap early (needed for both sizes) ----------------
        icon_pixmap: QPixmap | None = None
        if isinstance(icon_name, QPixmap):
            icon_pixmap = icon_name
        elif icon_name:
            icon_size = t.sizing.icon_lg if size == "hero" else t.sizing.icon_ml
            icon_tone = "accent" if size == "hero" and variant == "default" else tone
            icon_pixmap = make_pixmap(icon_name, tone=icon_tone, size=icon_size)

        if size == "hero":
            self._build_hero(t, title, value, icon_pixmap, variant, tone)
        else:
            self._build_compact(t, title, value, icon_pixmap, variant, tone)

    # -- Compact layout (backward-compatible 64 px) ---------------------------

    def _build_compact(
        self, t, title: str, value: str, icon_pixmap: QPixmap | None,
        variant: str, tone: str,
    ) -> None:
        self.setMinimumWidth(160)
        self.setFixedHeight(64)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        content = QWidget()
        content_layout = QHBoxLayout(content)
        content_layout.setContentsMargins(
            t.spacing.card_padding_h - 10,   # 14
            t.spacing.field_gap,             # 10
            t.spacing.card_padding_h - 10,
            t.spacing.field_gap,
        )
        content_layout.setSpacing(t.spacing.field_gap)

        # Icon
        self._icon_label = None
        if icon_pixmap:
            self._icon_label = QLabel()
            self._icon_label.setPixmap(icon_pixmap)
            self._icon_label.setFixedSize(t.sizing.icon_ml, t.sizing.icon_ml)
            content_layout.addWidget(self._icon_label, 0, Qt.AlignmentFlag.AlignVCenter)

        # Text stack
        text_box = QVBoxLayout()
        text_box.setSpacing(t.spacing.xs)

        self._value_label = QLabel(value)
        self._value_label.setProperty("role", "h2")
        text_box.addWidget(self._value_label)

        caption = QLabel(title)
        caption.setProperty("role", "caption")
        text_box.addWidget(caption)

        content_layout.addLayout(text_box, 1)
        outer.addWidget(content, 1)

        self._add_variant_border(outer, t, variant)

    # -- Hero layout (spacious dashboard KPI) ---------------------------------

    def _build_hero(
        self, t, title: str, value: str, icon_pixmap: QPixmap | None,
        variant: str, tone: str,
    ) -> None:
        self.setMinimumWidth(180)
        self.setFixedHeight(100)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        content = QWidget()
        content_layout = QHBoxLayout(content)
        content_layout.setContentsMargins(
            t.spacing.card_padding_h,
            t.spacing.card_padding_v,
            t.spacing.card_padding_h,
            t.spacing.card_padding_v,
        )
        content_layout.setSpacing(t.spacing.lg)

        # Icon with tinted background circle
        self._icon_label = None
        if icon_pixmap:
            bg_color = t.colors.accent_subtle
            circle = _IconCircle(icon_pixmap, bg_color, diameter=40, parent=content)
            content_layout.addWidget(circle, 0, Qt.AlignmentFlag.AlignVCenter)
            self._icon_label = circle

        # Text stack — value on top, generous gap to caption
        text_box = QVBoxLayout()
        text_box.setSpacing(t.spacing.xs)

        self._value_label = QLabel(value)
        self._value_label.setProperty("role", "stat")
        text_box.addWidget(self._value_label)

        caption = QLabel(title)
        caption.setProperty("role", "muted")
        text_box.addWidget(caption)

        content_layout.addLayout(text_box, 1)
        outer.addWidget(content, 1)

    # -- Shared helpers -------------------------------------------------------

    def _add_variant_border(self, layout: QVBoxLayout, t, variant: str) -> None:
        """Add a colored bottom border for semantic variants (compact only)."""
        _variant_colors = {
            "success": t.colors.status_success,
            "warning": t.colors.status_warning,
            "error": t.colors.status_error,
            "info": t.colors.status_info,
        }
        if variant != "default" and variant in _variant_colors:
            color = _variant_colors[variant]
            border = QFrame()
            border.setFixedHeight(3)
            border.setStyleSheet(
                f"background-color: {color};"
                f" border: none;"
                f" border-bottom-left-radius: {t.radius.md}px;"
                f" border-bottom-right-radius: {t.radius.md}px;"
            )
            layout.addWidget(border, 0, Qt.AlignmentFlag.AlignBottom)
        elif variant == "accent":
            border = QFrame()
            border.setFixedHeight(3)
            border.setProperty("role", "separator")
            layout.addWidget(border, 0, Qt.AlignmentFlag.AlignBottom)

    def set_value(self, text: str) -> None:
        self._value_label.setText(text)
        self.setAccessibleDescription(f"{self.accessibleName()}: {text}")
