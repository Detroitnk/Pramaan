"""Scan Configuration settings page."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QLineEdit,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.config import AfterScanAction, DesktopConfig
from app.ui.views.settings_view import BaseSettingsPage
from app.ui.themes.theme_manager import current_theme


class ScanPage(BaseSettingsPage):
    """Settings page for Scanning defaults and behaviors."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()
        self._loading = False

    def _build_ui(self) -> None:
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

        # Hashing Group
        hash_group = QGroupBox("Hash Algorithms")
        hash_group.setProperty("role", "card")
        hash_layout = QVBoxLayout(hash_group)
        
        self._chk_md5 = QCheckBox("MD5 (Fast, Legacy)")
        self._chk_sha1 = QCheckBox("SHA-1 (Legacy)")
        self._chk_sha256 = QCheckBox("SHA-256 (Recommended)")
        self._chk_sha512 = QCheckBox("SHA-512 (Secure)")
        
        for chk in (self._chk_md5, self._chk_sha1, self._chk_sha256, self._chk_sha512):
            chk.stateChanged.connect(self._on_changed)
            hash_layout.addWidget(chk)
            
        main_layout.addWidget(hash_group)

        # File Filters Group
        filter_group = QGroupBox("File Filters & Behavior")
        filter_group.setProperty("role", "card")
        filter_layout = QFormLayout(filter_group)
        
        self._chk_hidden = QCheckBox("Scan hidden files and directories")
        self._chk_hidden.stateChanged.connect(self._on_changed)
        filter_layout.addRow("", self._chk_hidden)

        self._chk_symlinks = QCheckBox("Follow symbolic links")
        self._chk_symlinks.stateChanged.connect(self._on_changed)
        filter_layout.addRow("", self._chk_symlinks)
        
        self._chk_recursive = QCheckBox("Recursive scanning")
        self._chk_recursive.stateChanged.connect(self._on_changed)
        filter_layout.addRow("", self._chk_recursive)

        self._max_size_spin = QSpinBox()
        self._max_size_spin.setRange(0, 999999)
        self._max_size_spin.setSpecialValueText("Unlimited")
        self._max_size_spin.setSuffix(" MB")
        self._max_size_spin.valueChanged.connect(self._on_changed)
        filter_layout.addRow("Max File Size:", self._max_size_spin)
        
        self._exclude_edit = QLineEdit()
        self._exclude_edit.setPlaceholderText("e.g. *.tmp, .git, node_modules")
        self._exclude_edit.textChanged.connect(self._on_changed)
        filter_layout.addRow("Exclude Patterns:", self._exclude_edit)

        main_layout.addWidget(filter_group)

        # Advanced Group
        adv_group = QGroupBox("Advanced")
        adv_group.setProperty("role", "card")
        adv_layout = QFormLayout(adv_group)

        self._chunk_size_spin = QSpinBox()
        self._chunk_size_spin.setRange(1, 1024)
        self._chunk_size_spin.setSuffix(" MB")
        self._chunk_size_spin.valueChanged.connect(self._on_changed)
        adv_layout.addRow("Chunk Size:", self._chunk_size_spin)
        
        self._chk_stats = QCheckBox("Collect advanced statistics")
        self._chk_stats.stateChanged.connect(self._on_changed)
        adv_layout.addRow("", self._chk_stats)

        main_layout.addWidget(adv_group)

        # Post-Scan Behavior Group
        behavior_group = QGroupBox("Post-Scan Behavior")
        behavior_group.setProperty("role", "card")
        behavior_layout = QFormLayout(behavior_group)

        self._combo_after_scan = QComboBox()
        self._combo_after_scan.addItem("Show Completion Hub", AfterScanAction.SHOW_HUB.value)
        self._combo_after_scan.addItem("Open Export Center", AfterScanAction.OPEN_EXPORT.value)
        self._combo_after_scan.addItem("Stay on Scan Page", AfterScanAction.STAY.value)
        self._combo_after_scan.currentIndexChanged.connect(self._on_changed)
        behavior_layout.addRow("After Scan Completes:", self._combo_after_scan)

        main_layout.addWidget(behavior_group)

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
            # Algorithms
            algos = config.default_algorithms or []
            self._chk_md5.setChecked("MD5" in algos)
            self._chk_sha1.setChecked("SHA1" in algos)
            self._chk_sha256.setChecked("SHA256" in algos)
            self._chk_sha512.setChecked("SHA512" in algos)

            # Filters
            self._chk_hidden.setChecked(config.scan_hidden_files)
            self._chk_symlinks.setChecked(config.follow_symlinks)
            self._chk_recursive.setChecked(config.recursive_scan)
            
            # 0 means unlimited
            mb_size = config.max_file_size // (1024 * 1024)
            self._max_size_spin.setValue(mb_size)
            
            patterns = config.default_exclude_patterns or []
            self._exclude_edit.setText(", ".join(patterns))

            # Advanced
            chunk_mb = max(1, config.default_chunk_size // (1024 * 1024))
            self._chunk_size_spin.setValue(chunk_mb)
            
            self._chk_stats.setChecked(config.collect_stats)

            # Post-Scan Behavior
            idx = self._combo_after_scan.findData(config.after_scan_action.value)
            if idx >= 0:
                self._combo_after_scan.setCurrentIndex(idx)

        finally:
            self._loading = False

    def save_config(self, config: DesktopConfig) -> None:
        # Algorithms
        algos = []
        if self._chk_md5.isChecked(): algos.append("MD5")
        if self._chk_sha1.isChecked(): algos.append("SHA1")
        if self._chk_sha256.isChecked(): algos.append("SHA256")
        if self._chk_sha512.isChecked(): algos.append("SHA512")
        
        if not algos:
            algos = ["SHA256"]  # Fallback safety
        config.default_algorithms = algos

        # Filters
        config.scan_hidden_files = self._chk_hidden.isChecked()
        config.follow_symlinks = self._chk_symlinks.isChecked()
        config.recursive_scan = self._chk_recursive.isChecked()
        
        config.max_file_size = self._max_size_spin.value() * 1024 * 1024
        
        text = self._exclude_edit.text()
        if text.strip():
            patterns = [p.strip() for p in text.split(",") if p.strip()]
            config.default_exclude_patterns = patterns
        else:
            config.default_exclude_patterns = []

        # Advanced
        config.default_chunk_size = self._chunk_size_spin.value() * 1024 * 1024
        config.collect_stats = self._chk_stats.isChecked()

        # Post-Scan Behavior
        config.after_scan_action = AfterScanAction(self._combo_after_scan.currentData())
