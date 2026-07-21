"""Visual effect helpers.

Qt style sheets cannot express soft shadows, so premium elevation is applied
programmatically with :class:`QGraphicsDropShadowEffect`. Centralizing it here
keeps the "look" consistent and reads the elevation tokens from the active
theme, so cards across the app share one diffuse, product-grade shadow rather
than ad-hoc drop shadows.

Also provides a tiny opacity fade-in used for tasteful, fast view transitions.
"""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QObject
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QGraphicsDropShadowEffect, QGraphicsOpacityEffect, QWidget

from app.ui.themes.base import Theme

#: Neutral shadow base color; alpha comes from the elevation token.
_SHADOW_RGB = (16, 24, 40)
_SHADOW_RGB_DARK = (0, 0, 0)


def apply_shadow(widget: QWidget, level: str = "overlay") -> QGraphicsDropShadowEffect:
    """Attach a soft drop shadow to ``widget``.
    
    Automatically detects light/dark mode based on the widget's palette if no theme is given.
    """
    is_dark = widget.palette().window().color().lightness() < 128
    
    # Standard extremely subtle elevation for overlays (modals, toasts)
    blur, y_offset, alpha = 24, 8, 40
    
    rgb = _SHADOW_RGB_DARK if is_dark else _SHADOW_RGB
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur)
    effect.setXOffset(0)
    effect.setYOffset(y_offset)
    color = QColor(*rgb)
    color.setAlpha(alpha if not is_dark else min(255, alpha * 3))
    effect.setColor(color)
    widget.setGraphicsEffect(effect)
    return effect


def fade_in(widget: QWidget, duration_ms: int = 140, parent: QObject | None = None) -> QPropertyAnimation:
    """Fade ``widget`` in from transparent to opaque -- a fast, subtle transition.

    Used on view switches. Returns the animation (kept alive by the caller or by
    the widget via the effect's parent) so it is not garbage-collected mid-run.
    """
    effect = QGraphicsOpacityEffect(widget)
    widget.setGraphicsEffect(effect)
    animation = QPropertyAnimation(effect, b"opacity", parent or widget)
    animation.setDuration(duration_ms)
    animation.setStartValue(0.0)
    animation.setEndValue(1.0)
    animation.setEasingCurve(QEasingCurve.Type.OutCubic)
    animation.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)
    return animation
