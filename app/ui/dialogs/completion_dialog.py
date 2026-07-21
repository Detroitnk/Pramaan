"""Scan completion modal dialog."""

from __future__ import annotations

import logging
from PySide6.QtCore import QEvent, QPropertyAnimation, Qt, Signal, QObject
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QDialog,
    QGraphicsOpacityEffect,
    QVBoxLayout,
    QWidget,
)

from app.config import WindowState
from app.constants import ANIM_COMPLETION_FADE_MS
from app.services.config_service import ConfigService
from app.ui.models.completion_summary import CompletionSummary
from app.ui.views.completion_hub import CompletionHub

logger = logging.getLogger(__name__)

DEFAULT_COMPLETION_DIALOG_SIZE = (680, 520)
MIN_COMPLETION_DIALOG_SIZE = (580, 440)

class CompletionDialog(QDialog):
    """Window-modal dialog wrapping the CompletionHub for post-scan actions.
    
    Acts as a thin lifecycle and presentation container, delegating all 
    business logic and layout to the embedded CompletionHub widget.
    """

    action_export = Signal(str)
    action_view_results = Signal()

    def __init__(self, parent: QWidget, config_service: ConfigService | None = None) -> None:
        super().__init__(parent)
        self._config_service = config_service
        
        self.setWindowTitle("Scan Complete")
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)
        
        self.setProperty("role", "dialog")
        self.setMinimumSize(MIN_COMPLETION_DIALOG_SIZE[0], MIN_COMPLETION_DIALOG_SIZE[1])
        
        self._hub = CompletionHub(self)
        self._hub.setVisible(True)
        
        # Forward signals
        self._hub.action_export.connect(self.action_export)
        self._hub.action_view_results.connect(self.action_view_results)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._hub)
        
        # Setup fade animation
        self._opacity = QGraphicsOpacityEffect(self._hub)
        self._hub.setGraphicsEffect(self._opacity)
        self._opacity.setOpacity(0.0)
        
        self._fade_anim = QPropertyAnimation(self._opacity, b"opacity")
        self._fade_anim.setDuration(ANIM_COMPLETION_FADE_MS)
        self._fade_anim.setStartValue(0.0)
        self._fade_anim.setEndValue(1.0)
        self._fade_anim.finished.connect(self._on_fade_finished)

    def show_dialog(self, summary: CompletionSummary) -> None:
        """Initialize the hub data and fade in the dialog."""
        self._hub.set_summary(summary)
        
        # Restore geometry
        restored = False
        if self._config_service:
            state = self._config_service.config.dialog_states.get("completion")
            if state:
                if state.x is not None and state.y is not None:
                    # Clamp to screen geometry to avoid spawning off-screen
                    available_geometry = QGuiApplication.primaryScreen().availableGeometry()
                    new_x = max(available_geometry.left(), min(state.x, available_geometry.right() - state.width))
                    new_y = max(available_geometry.top(), min(state.y, available_geometry.bottom() - state.height))
                    self.setGeometry(new_x, new_y, state.width, state.height)
                    restored = True
                else:
                    self.resize(state.width, state.height)

        if not restored:
            self.resize(DEFAULT_COMPLETION_DIALOG_SIZE[0], DEFAULT_COMPLETION_DIALOG_SIZE[1])
            self._center_on_parent()
        
        self.show()
        
        if self._fade_anim.state() == QPropertyAnimation.State.Running:
            self._fade_anim.stop()
        self._fade_anim.setDirection(QPropertyAnimation.Direction.Forward)
        self._fade_anim.start()

    def fade_out(self) -> None:
        """Fade out the dialog before closing."""
        if self._fade_anim.state() == QPropertyAnimation.State.Running:
            self._fade_anim.stop()
        self._fade_anim.setDirection(QPropertyAnimation.Direction.Backward)
        self._fade_anim.start()
        
    def _on_fade_finished(self) -> None:
        if self._fade_anim.direction() == QPropertyAnimation.Direction.Backward:
            self.close()

    def _center_on_parent(self) -> None:
        # Ensure layout calculation is complete before Qt centers the dialog
        # natively over its parent window (see UI-001). The previous manual
        # move() override is removed to restore native Qt centering.
        self.adjustSize()

    def closeEvent(self, event) -> None:
        if self._config_service:
            state = WindowState(
                width=self.width(),
                height=self.height(),
                x=self.x(),
                y=self.y(),
                maximized=self.isMaximized(),
            )
            self._config_service.config.dialog_states["completion"] = state
            self._config_service.save()
            
        super().closeEvent(event)
        parent = self.parentWidget()
        if parent:
            parent.setFocus()
