"""Orchestrates the application startup sequence.

This controller tracks the application boot progress, emitting progress signals
as each step is entered. It operates completely decoupled from the UI layer.
"""

import logging
from typing import List

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QApplication

from app.startup.startup_step import StartupStep

logger = logging.getLogger(__name__)


class StartupController(QObject):
    """Coordinates startup steps and broadcasts progress."""
    
    # Emitted with (percentage: int, message: str)
    progress_changed = Signal(int, str)
    
    # Emitted when the entire startup sequence has completed
    finished = Signal()
    
    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._steps: List[StartupStep] = []
        self._accumulated_weight = 0
        
    def register_step(self, step: StartupStep) -> None:
        """Register a new startup step metadata to the pipeline."""
        self._steps.append(step)
        
    def begin_step(self, name: str) -> None:
        """Advance progress to the specified step and force a UI repaint."""
        step = next((s for s in self._steps if s.name == name), None)
        if not step:
            logger.warning("Startup step '%s' not found.", name)
            return
            
        total_weight = sum(s.weight for s in self._steps)
        if total_weight == 0:
            total_weight = 1
            
        progress = int((self._accumulated_weight / total_weight) * 100)
        
        try:
            from app.diagnostics.instrumentation import log_event, set_state
            set_state("Startup")
            log_event("SYSTEM", "startup_step", sub_stage=name)
        except ImportError:
            pass
            
        self.progress_changed.emit(progress, step.description)
        
        # Advance weight for the NEXT calculation
        self._accumulated_weight += step.weight
        
        # Force UI repaint so the splash screen displays the progress immediately
        # before the main thread executes the heavy initialization logic.
        app = QApplication.instance()
        if app:
            app.processEvents()
            
    def finish(self) -> None:
        """Complete the startup sequence."""
        try:
            from app.diagnostics.instrumentation import log_event
            log_event("SYSTEM", "startup_finished")
        except ImportError:
            pass
        self.progress_changed.emit(100, "Ready")
        
        app = QApplication.instance()
        if app:
            app.processEvents()
            
        logger.info("Application boot sequence complete.")
        self.finished.emit()
