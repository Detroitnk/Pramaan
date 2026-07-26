"""Performance & Advanced settings page."""

from __future__ import annotations

import multiprocessing

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QFormLayout,
    QGroupBox,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.config import DesktopConfig
from app.ui.views.settings_view import BaseSettingsPage


class PerformancePage(BaseSettingsPage):
    """Settings page for resource management and advanced feature flags."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()
        self._loading = False

    def _build_ui(self) -> None:
        from app.ui.themes.theme_manager import current_theme
        t = current_theme()
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setProperty("role", "transparent")

        container = QWidget()
        container.setProperty("role", "transparent")
        main_layout = QVBoxLayout(container)
        main_layout.setContentsMargins(0, 0, 16, 0)
        main_layout.setSpacing(t.spacing.section_spacing)

        # Resource Management Group
        res_group = QGroupBox("Resource Management")
        res_group.setProperty("role", "card")
        res_layout = QFormLayout(res_group)

        self._thread_spin = QSpinBox()
        try:
            max_cores = max(1, multiprocessing.cpu_count())
            self._thread_spin.setRange(1, max_cores + 2)
        except Exception:
            self._thread_spin.setRange(1, 32)
        self._thread_spin.valueChanged.connect(self._on_changed)
        res_layout.addRow("Worker Threads:", self._thread_spin)

        self._memory_spin = QSpinBox()
        self._memory_spin.setRange(256, 32768)
        self._memory_spin.setSingleStep(256)
        self._memory_spin.setSuffix(" MB")
        self._memory_spin.valueChanged.connect(self._on_changed)
        res_layout.addRow("Memory Cache Limit:", self._memory_spin)

        main_layout.addWidget(res_group)

        # Advanced Flags Group
        adv_group = QGroupBox("Advanced Features")
        adv_group.setProperty("role", "card")
        adv_layout = QVBoxLayout(adv_group)

        self._chk_verbose_logging = QCheckBox("Enable verbose diagnostic logging")
        self._chk_verbose_logging.setToolTip(
            "Logs additional diagnostic detail (DEBUG level). Applied "
            "immediately; no restart required."
        )
        self._chk_verbose_logging.stateChanged.connect(self._on_changed)
        adv_layout.addWidget(self._chk_verbose_logging)

        # SET-004: the anonymous-telemetry toggle was removed. There is no
        # telemetry backend, so exposing the control implied a behaviour that
        # did not exist. The config field is retained for compatibility but is
        # no longer user-facing.

        main_layout.addWidget(adv_group)

        main_layout.addStretch()
        
        scroll.setWidget(container)
        
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(scroll)

    def _on_changed(self) -> None:
        if not self._loading:
            self.changed.emit()

    def load_config(self, config: DesktopConfig) -> None:
        self._loading = True
        try:
            # Resources
            self._thread_spin.setValue(config.max_worker_threads)
            self._memory_spin.setValue(config.max_cache_size_mb)
            
            # Flags
            self._chk_verbose_logging.setChecked(config.log_level == "DEBUG")

        finally:
            self._loading = False

    def save_config(self, config: DesktopConfig) -> None:
        # Resources
        config.max_worker_threads = self._thread_spin.value()
        config.max_cache_size_mb = self._memory_spin.value()

        # Flags
        config.log_level = "DEBUG" if self._chk_verbose_logging.isChecked() else "INFO"
