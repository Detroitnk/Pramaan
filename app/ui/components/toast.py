"""Non-blocking toast notifications.

Subtle, animated pop-up messages that slide in from the bottom-right corner and
auto-dismiss after a few seconds. Used for lightweight user feedback ("Hash
copied", "Export completed") without interrupting workflow with a modal dialog.

Usage::

    toast = ToastManager(parent_widget)
    toast.show_toast("Hash copied to clipboard", variant="success")
"""

from __future__ import annotations

from PySide6.QtCore import (
    QEasingCurve,
    QPoint,
    QPropertyAnimation,
    QSequentialAnimationGroup,
    QTimer,
    Qt,
)
from PySide6.QtWidgets import QFrame, QGraphicsOpacityEffect, QHBoxLayout, QLabel, QWidget

from app.ui.icons import make_pixmap
from app.ui.themes.theme_manager import current_theme

#: Icon names per variant.
_VARIANT_ICON: dict[str, str] = {
    "success": "check-circle",
    "info": "info",
    "warning": "alert-triangle",
    "error": "alert-triangle",
}

#: Maximum toasts visible at once.
_MAX_VISIBLE = 4

#: Auto-dismiss delay in milliseconds.
_DISMISS_MS = 3200


class _Toast(QFrame):
    """A single toast notification widget."""

    def __init__(self, message: str, variant: str = "info", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setProperty("role", "toast")
        self.setFixedHeight(44)
        self.setMinimumWidth(260)
        self.setMaximumWidth(420)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        t = current_theme()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(t.spacing.md, t.spacing.sm, t.spacing.lg, t.spacing.sm)
        layout.setSpacing(t.spacing.field_gap)

        # Icon.
        icon_name = _VARIANT_ICON.get(variant, "info")
        tone = "accent" if variant == "info" else "primary"
        icon_label = QLabel()
        icon_label.setPixmap(make_pixmap(icon_name, tone=tone, size=t.sizing.icon_md))
        icon_label.setFixedSize(t.sizing.icon_md, t.sizing.icon_md)
        layout.addWidget(icon_label)

        text = QLabel(message)
        text.setProperty("role", "body")
        text.setWordWrap(False)
        layout.addWidget(text, 1)

        # Opacity effect for fade in/out.
        self._opacity = QGraphicsOpacityEffect(self)
        self._opacity.setOpacity(0.0)
        self.setGraphicsEffect(self._opacity)
        
        # Note: Qt does not support multiple graphics effects on a single widget
        # natively without a container. We prioritize the opacity animation
        # over the shadow for Toasts to obey the 'no widget hierarchy changes' rule.

    def animate_in(self, on_finished=None) -> None:
        """Fade + slide in."""
        self._group = QSequentialAnimationGroup(self)

        fade = QPropertyAnimation(self._opacity, b"opacity", self)
        fade.setDuration(180)
        fade.setStartValue(0.0)
        fade.setEndValue(1.0)
        fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._group.addAnimation(fade)
        self._group.start()

    def animate_out(self, on_finished=None) -> None:
        """Fade out then call ``on_finished``."""
        fade = QPropertyAnimation(self._opacity, b"opacity", self)
        fade.setDuration(220)
        fade.setStartValue(1.0)
        fade.setEndValue(0.0)
        fade.setEasingCurve(QEasingCurve.Type.InCubic)
        if on_finished:
            fade.finished.connect(on_finished)
        fade.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        """Click to dismiss immediately."""
        self.animate_out(lambda: self.deleteLater())


class ToastManager:
    """Manages the lifecycle and stacking of toast notifications.

    Attach to a parent widget (typically MainWindow) and call
    :meth:`show_toast` to display messages.
    """

    def __init__(self, parent: QWidget) -> None:
        self._parent = parent
        self._active: list[_Toast] = []

    def show_toast(self, message: str, variant: str = "info") -> None:
        """Show a non-blocking toast notification.

        Args:
            message: Short text to display.
            variant: One of ``"success"``, ``"info"``, ``"warning"``, ``"error"``.
        """
        toast = _Toast(message, variant, self._parent)
        self._active.append(toast)

        # Trim old toasts if too many.
        while len(self._active) > _MAX_VISIBLE:
            old = self._active.pop(0)
            old.animate_out(lambda t=old: t.deleteLater())

        self._reposition()
        toast.show()
        toast.raise_()
        toast.animate_in()

        # Auto-dismiss.
        QTimer.singleShot(
            _DISMISS_MS,
            lambda: self._dismiss(toast),
        )

    def _dismiss(self, toast: _Toast) -> None:
        """Fade out and remove a toast."""
        if toast not in self._active:
            return
        self._active.remove(toast)
        toast.animate_out(lambda: (toast.deleteLater(), self._reposition()))

    def _reposition(self) -> None:
        """Stack toasts from bottom-right of parent."""
        parent = self._parent
        margin = 20
        bottom = parent.height() - margin
        right = parent.width() - margin

        for toast in reversed(self._active):
            toast.adjustSize()
            w = toast.width()
            h = toast.height()
            bottom -= h
            toast.move(QPoint(right - w, bottom))
            bottom -= 8  # gap between toasts
