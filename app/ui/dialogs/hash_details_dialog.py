"""Hash Details dialog.

A professional, non-modal dialog showing complete file information and every
generated hash digest with individual Copy buttons, Copy All, Open Folder, and
Reveal File actions. Opened by double-clicking a row in the results table.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.ui.themes.theme_manager import current_theme

from folderhash.models import FileStatus, HashResult

from app.ui.icons import make_icon, make_pixmap
from app.utils.formatters import format_size

#: Status label map (reused from data_table).
_STATUS_LABEL = {
    FileStatus.HASHED: "Hashed",
    FileStatus.SKIPPED: "Skipped",
    FileStatus.ERROR: "Error",
}


class HashDetailsDialog(QDialog):
    """Professional dialog showing file info and all hash digests."""

    #: Emitted when any text is copied, carrying the description for a toast.
    copied = Signal(str)

    def __init__(self, result: HashResult, parent=None) -> None:
        super().__init__(parent)
        self._result = result
        record = result.record

        self.setWindowTitle("Hash Details")
        self.setMinimumSize(520, 400)
        self.resize(580, min(560, 400 + len(result.digests) * 52))
        self.setWindowFlags(
            Qt.WindowType.Dialog
            | Qt.WindowType.WindowCloseButtonHint
            | Qt.WindowType.WindowTitleHint
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        
        from app.ui.effects import apply_shadow
        apply_shadow(self)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        content = QWidget()
        scroll.setWidget(content)
        root.addWidget(scroll, 1)

        t = current_theme()
        body = QVBoxLayout(content)
        body.setContentsMargins(t.spacing.content_margin, t.spacing.card_padding_v, t.spacing.content_margin, t.spacing.lg)
        body.setSpacing(t.spacing.section_gap)

        # -- File Info Section ------------------------------------------------
        info_card = QFrame()
        info_card.setProperty("role", "card")
        info_layout = QVBoxLayout(info_card)
        info_layout.setContentsMargins(t.spacing.card_padding_h, t.spacing.card_padding_v, t.spacing.card_padding_h, t.spacing.card_padding_v)
        info_layout.setSpacing(t.spacing.sm)

        # Header.
        header = QHBoxLayout()
        header.setSpacing(t.spacing.field_gap)
        file_icon = QLabel()
        file_icon.setPixmap(make_pixmap("file-text", tone="accent", size=t.sizing.icon_lg))
        header.addWidget(file_icon)
        file_name = QLabel(record.relative_path.name)
        file_name.setProperty("role", "h2")
        header.addWidget(file_name, 1)
        header.addStretch()
        body.addWidget(info_card)

        status_text = _STATUS_LABEL.get(result.status, result.status.value)
        info_layout.addLayout(header)

        # Key-value rows.
        self._add_kv(info_layout, "File Name", record.relative_path.name)
        self._add_kv(info_layout, "Relative Path", record.relative_path.as_posix())
        self._add_kv(info_layout, "Absolute Path", str(record.path))
        if record.size is not None:
            self._add_kv(info_layout, "Size", f"{format_size(record.size)} ({record.size:,} bytes)")
        self._add_kv(info_layout, "Status", status_text)
        if result.error:
            self._add_kv(info_layout, "Error", result.error)

        # -- Hash Digests Section ---------------------------------------------
        if result.digests:
            hash_card = QFrame()
            hash_card.setProperty("role", "card")
            hash_layout = QVBoxLayout(hash_card)
            hash_layout.setContentsMargins(t.spacing.card_padding_h, t.spacing.card_padding_v, t.spacing.card_padding_h, t.spacing.card_padding_v)
            hash_layout.setSpacing(t.spacing.field_gap)

            hash_header = QHBoxLayout()
            hash_header.setSpacing(t.spacing.sm)
            hash_icon = QLabel()
            hash_icon.setPixmap(make_pixmap("hash", tone="accent", size=t.sizing.icon_md))
            hash_header.addWidget(hash_icon)
            hash_title = QLabel("Hash Digests")
            hash_title.setProperty("role", "h3")
            hash_header.addWidget(hash_title)
            hash_header.addStretch()

            count_label = QLabel(f"{len(result.digests)} algorithm{'s' if len(result.digests) != 1 else ''}")
            count_label.setProperty("role", "caption")
            hash_header.addWidget(count_label)
            hash_layout.addLayout(hash_header)

            # Separator.
            sep = QFrame()
            sep.setProperty("role", "separator")
            sep.setFixedHeight(1)
            hash_layout.addWidget(sep)

            self._copy_buttons = []
            for algo, digest in result.digests.items():
                row = self._hash_row(algo, digest)
                hash_layout.addWidget(row)

            # Sequential tab order through copy buttons
            for i in range(len(self._copy_buttons) - 1):
                QWidget.setTabOrder(self._copy_buttons[i], self._copy_buttons[i+1])

            body.addWidget(hash_card)

        # -- Action Buttons ---------------------------------------------------
        actions = QHBoxLayout()
        actions.setContentsMargins(t.spacing.content_margin, 0, t.spacing.content_margin, t.spacing.card_padding_v)
        actions.setSpacing(t.spacing.field_gap)
        
        actions.addStretch()

        if result.digests:
            copy_all = QPushButton("  Copy All Hashes")
            copy_all.setProperty("variant", "primary")
            copy_all.setIcon(make_icon("copy", tone="on_accent", size=t.sizing.icon_sm))
            copy_all.setIconSize(QSize(t.sizing.icon_sm, t.sizing.icon_sm))
            copy_all.setCursor(Qt.CursorShape.PointingHandCursor)
            copy_all.clicked.connect(self._copy_all)
            actions.addWidget(copy_all)

        open_folder = QPushButton("  Open Folder")
        open_folder.setProperty("variant", "ghost")
        open_folder.setIcon(make_icon("folder-open", size=t.sizing.icon_sm))
        open_folder.setIconSize(QSize(t.sizing.icon_sm, t.sizing.icon_sm))
        open_folder.setCursor(Qt.CursorShape.PointingHandCursor)
        open_folder.clicked.connect(self._open_folder)
        actions.addWidget(open_folder)

        reveal = QPushButton("  Reveal File")
        reveal.setProperty("variant", "ghost")
        reveal.setIcon(make_icon("arrow-right", size=t.sizing.icon_sm))
        reveal.setIconSize(QSize(t.sizing.icon_sm, t.sizing.icon_sm))
        reveal.setCursor(Qt.CursorShape.PointingHandCursor)
        reveal.clicked.connect(self._reveal_file)
        actions.addWidget(reveal)

        root.addLayout(actions)

    def _add_kv(self, layout: QVBoxLayout, key: str, value: str) -> None:
        """Add a key-value row."""
        t = current_theme()
        row = QHBoxLayout()
        row.setSpacing(t.spacing.md)
        k = QLabel(key)
        k.setProperty("role", "muted")
        k.setFixedWidth(100)
        row.addWidget(k)
        v = QLabel(value)
        v.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        v.setWordWrap(True)
        row.addWidget(v, 1)
        layout.addLayout(row)

    def _hash_row(self, algo: str, digest: str) -> QWidget:
        """Create an algorithm + digest + copy button row."""
        t = current_theme()

        container = QWidget()
        row = QHBoxLayout(container)
        row.setContentsMargins(0, t.spacing.xs, 0, t.spacing.xs)
        row.setSpacing(t.spacing.field_gap)

        algo_label = QLabel(algo)
        algo_label.setProperty("role", "chip")
        algo_label.setFixedWidth(80)
        algo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row.addWidget(algo_label)

        digest_label = QLabel(digest)
        digest_label.setProperty("role", "mono")
        digest_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        digest_label.setWordWrap(True)
        row.addWidget(digest_label, 1)

        copy_btn = QPushButton()
        copy_btn.setIcon(make_icon("copy", tone="muted", size=t.sizing.icon_sm))
        copy_btn.setIconSize(QSize(t.sizing.icon_sm, t.sizing.icon_sm))
        
        fm = self.fontMetrics()
        min_dim = fm.height() * 1.5
        copy_btn.setMinimumSize(int(min_dim), int(min_dim))
        
        copy_btn.setProperty("variant", "ghost")
        copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        copy_btn.setToolTip(f"Copy {algo} hash")
        copy_btn.setAccessibleName(f"Copy {algo} hash")
        copy_btn.clicked.connect(lambda checked=False, d=digest, a=algo: self._copy_hash(a, d))
        row.addWidget(copy_btn)

        if hasattr(self, '_copy_buttons'):
            self._copy_buttons.append(copy_btn)

        return container

    def _copy_hash(self, algo: str, digest: str) -> None:
        """Copy a single hash to clipboard."""
        QGuiApplication.clipboard().setText(digest)
        self.copied.emit(f"{algo} hash copied")

    def _copy_all(self) -> None:
        """Copy all hashes as formatted text."""
        lines = [f"{algo}: {digest}" for algo, digest in self._result.digests.items()]
        QGuiApplication.clipboard().setText("\n".join(lines))
        self.copied.emit(f"All {len(lines)} hashes copied")

    def _open_folder(self) -> None:
        """Open the containing folder in the system file manager."""
        folder = self._result.record.path.parent
        if folder.exists():
            os.startfile(str(folder))  # noqa: S606 — Windows-only, intentional

    def _reveal_file(self) -> None:
        """Reveal (select) the file in Windows Explorer."""
        path = self._result.record.path
        if path.exists():
            subprocess.Popen(  # noqa: S603, S607
                ["explorer", "/select,", str(path)],
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
