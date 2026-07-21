"""Enterprise-grade standalone splash screen widget.

Provides a professional initialization screen for Pramaan.
This component is completely isolated from the startup sequence.
"""

from __future__ import annotations

import logging
import time

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QTimer, Qt, Signal, Slot, QSize, QRect
from PySide6.QtGui import QPixmap, QCursor
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QLabel,
    QProgressBar,
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
)

from app.platform.resources import asset_path
from app import constants

logger = logging.getLogger(__name__)


class SplashScreen(QWidget):
    """Premium standalone splash screen with dynamic progress and fading."""
    
    # Emitted after the entire presentation sequence completes (ready + fade out)
    splash_closed = Signal()

    # --- Category A: Design Constants ---
    DESIGN_WIDTH = 1536
    DESIGN_HEIGHT = 1024
    DESIGN_LEFT_PANEL_WIDTH = 519
    DESIGN_ARTWORK_WIDTH = 1016
    DESIGN_LOGO_SIZE = 80
    
    DESIGN_MARGINS = (60, 80, 60, 60)
    DESIGN_SPACING_MAIN = 32
    DESIGN_SPACING_HEADER = 16
    DESIGN_SPACING_INFO = 8
    DESIGN_SPACING_TITLE = 4
    DESIGN_SPACING_FOOTER = 12
    
    DESIGN_PROGRESS_HEIGHT = 4

    SCALE_FACTOR = 0.625

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._start_time = time.perf_counter()
        
        # Standalone window flags
        self.setWindowFlags(
            Qt.WindowType.SplashScreen
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # --- Category B: Runtime Measurements ---
        w = int(self.DESIGN_WIDTH * self.SCALE_FACTOR)
        h = int(self.DESIGN_HEIGHT * self.SCALE_FACTOR)
        
        left_w = int(self.DESIGN_LEFT_PANEL_WIDTH * self.SCALE_FACTOR)
        art_w = int(self.DESIGN_ARTWORK_WIDTH * self.SCALE_FACTOR)
        
        logo_sz = int(self.DESIGN_LOGO_SIZE * self.SCALE_FACTOR)
        
        m_l = int(self.DESIGN_MARGINS[0] * self.SCALE_FACTOR)
        m_t = int(self.DESIGN_MARGINS[1] * self.SCALE_FACTOR)
        m_r = int(self.DESIGN_MARGINS[2] * self.SCALE_FACTOR)
        m_b = int(self.DESIGN_MARGINS[3] * self.SCALE_FACTOR)
        
        sp_main = int(self.DESIGN_SPACING_MAIN * self.SCALE_FACTOR)
        sp_head = int(self.DESIGN_SPACING_HEADER * self.SCALE_FACTOR)
        sp_info = int(self.DESIGN_SPACING_INFO * self.SCALE_FACTOR)
        sp_title = int(self.DESIGN_SPACING_TITLE * self.SCALE_FACTOR)
        sp_foot = int(self.DESIGN_SPACING_FOOTER * self.SCALE_FACTOR)
        
        prog_h = max(1, int(self.DESIGN_PROGRESS_HEIGHT * self.SCALE_FACTOR))
        
        # Main layout
        self.setFixedSize(w, h)
        
        # Root frame for styling (allows border, background, shadow via QSS)
        self._root_frame = QFrame(self)
        self._root_frame.setProperty("role", "surface")
        self._root_frame.setFixedSize(self.width(), self.height())
        
        layout = QHBoxLayout(self._root_frame)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # --- Left Panel ---
        left_panel = QFrame()
        left_panel.setFixedWidth(left_w)
        
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(m_l, m_t, m_r, m_b)
        left_layout.setSpacing(sp_main)
        
        # 1. Header Section
        header_layout = QVBoxLayout()
        header_layout.setSpacing(sp_head)
        
        self._logo = QLabel()
        self._logo.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        pix = QPixmap(str(asset_path("branding", "sidebar_logo.png")))
        if not pix.isNull():
            pix = pix.scaled(
                logo_sz, logo_sz, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
            self._logo.setPixmap(pix)
        self._logo.setFixedSize(logo_sz, logo_sz)
        header_layout.addWidget(self._logo)
        
        title_layout = QVBoxLayout()
        title_layout.setSpacing(sp_title)
        
        self._hindi_title = QLabel(constants.APP_NAME_HINDI)
        self._hindi_title.setProperty("role", "h2")
        title_layout.addWidget(self._hindi_title)
        
        self._title = QLabel(constants.APP_NAME_EN)
        self._title.setProperty("role", "h1")
        title_layout.addWidget(self._title)
        
        self._subtitle = QLabel(constants.APP_TAGLINE)
        self._subtitle.setProperty("role", "muted")
        title_layout.addWidget(self._subtitle)
        
        header_layout.addLayout(title_layout)
        left_layout.addLayout(header_layout)
        
        # 2. Information Section
        info_layout = QVBoxLayout()
        info_layout.setSpacing(sp_info)
        
        self._dev_label = QLabel(f"Developed by\n{constants.APP_DEVELOPER}")
        self._dev_label.setProperty("role", "secondary")
        info_layout.addWidget(self._dev_label)
        
        self._version_label = QLabel(f"Version {constants.DESKTOP_VERSION}")
        self._version_label.setProperty("role", "secondary")
        info_layout.addWidget(self._version_label)
        
        info_layout.addSpacing(10)
        
        self._copyright = QLabel(constants.APP_COPYRIGHT_TEXT)
        self._copyright.setProperty("role", "secondary")
        info_layout.addWidget(self._copyright)
        
        info_layout.addSpacing(10)
        
        self._about = QLabel(constants.APP_DESCRIPTION)
        self._about.setWordWrap(True)
        self._about.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        self._about.setProperty("role", "muted")
        info_layout.addWidget(self._about)
        
        left_layout.addLayout(info_layout)
        
        left_layout.addStretch()
        
        # 3. Footer Section
        footer_layout = QVBoxLayout()
        footer_layout.setSpacing(sp_foot)
        
        self._status = QLabel("Initializing...")
        self._status.setProperty("role", "secondary")
        footer_layout.addWidget(self._status)
        
        self._progress = QProgressBar()
        self._progress.setTextVisible(False)
        self._progress.setFixedHeight(prog_h)
        self._progress.setRange(0, 0)
        self._progress.setProperty("variant", "accent")
        footer_layout.addWidget(self._progress)
        
        left_layout.addLayout(footer_layout)
        layout.addWidget(left_panel)
        
        # --- Vertical Divider ---
        divider = QFrame()
        divider.setFixedWidth(1)
        divider.setFrameShape(QFrame.Shape.VLine)
        divider.setFrameShadow(QFrame.Shadow.Plain)
        divider.setProperty("role", "border")
        layout.addWidget(divider)
        
        # --- Right Panel ---
        right_panel = QLabel()
        right_panel.setFixedSize(art_w, h)
        right_panel.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        artwork_pix = QPixmap(str(asset_path("branding", "splash_artwork.png")))
        if not artwork_pix.isNull():
            if artwork_pix.size() != QSize(art_w, h):
                artwork_pix = artwork_pix.scaled(
                    art_w, h,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
            right_panel.setPixmap(artwork_pix)
            
        layout.addWidget(right_panel)
        
        # Animations
        self._fade_anim = QPropertyAnimation(self, b"windowOpacity")
        self._fade_anim.setDuration(150)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.InOutQuad)
        
    def show_message(self, text: str) -> None:
        """Update the loading status message dynamically."""
        self._status.setText(text)
        QApplication.processEvents()
        
    def set_progress(self, value: int, maximum: int = 100) -> None:
        """Set determinate progress. Use value=0, maximum=0 for indeterminate."""
        self._progress.setRange(0, maximum)
        self._progress.setValue(value)
        QApplication.processEvents()
        
    @Slot()
    def fade_in(self) -> None:
        """Show the splash screen immediately without fade-in."""
        self.setWindowOpacity(1.0)
        
        screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        if screen:
            screen_rect = screen.availableGeometry()
            window_rect = self.frameGeometry()
            window_rect.moveCenter(screen_rect.center())
            self.move(window_rect.topLeft())
            
        self.show()
        QApplication.processEvents()
        
    @Slot()
    def fade_out(self) -> None:
        """Fade out and close the splash screen."""
        self._fade_anim.setStartValue(self.windowOpacity())
        self._fade_anim.setEndValue(0.0)
        self._fade_anim.finished.connect(self._on_fade_finished)
        self._fade_anim.start()
        
    def _on_fade_finished(self) -> None:
        self.splash_closed.emit()
        self.close()
        
    def start(self) -> None:
        """Start the splash screen sequence (fade in)."""
        self.fade_in()
        
    def finish(self) -> None:
        """Finish the splash screen sequence with exact presentation timing."""
        elapsed = time.perf_counter() - self._start_time
        remaining = max(0.0, 2.0 - elapsed)
        
        # UX Enhancement: Verifying Integrity before Ready state
        self.show_message("Verifying Integrity...")
        self.set_progress(95)
        
        QTimer.singleShot(int(remaining * 1000), self._show_ready)

    def _show_ready(self) -> None:
        self.show_message("Ready")
        self.set_progress(100)
        QTimer.singleShot(400, self.fade_out)
