"""Algorithm selection widget.

A checkbox list of every algorithm the engine registry offers, grouped by family
(SHA-2, SHA-3, BLAKE2, Checksums, Legacy) with Select All / Deselect All
actions. Commonly used algorithms (SHA256, MD5) are highlighted. The available
algorithm names come straight from the engine -- never hard-coded here -- so the
picker always matches the engine (see ``.ai-docs/UI_DESIGN_SYSTEM.md`` ->
Algorithm Picker).
"""

from __future__ import annotations

from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.ui.themes.theme_manager import current_theme

#: Grouping of algorithm display names into families for presentation.
_FAMILIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("SHA-2", ("SHA224", "SHA256", "SHA384", "SHA512")),
    ("SHA-3", ("SHA3-224", "SHA3-256", "SHA3-384", "SHA3-512")),
    ("BLAKE2", ("BLAKE2b", "BLAKE2s")),
    ("Checksums", ("CRC32", "Adler32")),
    ("Legacy", ("MD5", "SHA1")),
)

#: Algorithms highlighted as common defaults.
_RECOMMENDED: frozenset[str] = frozenset({"SHA256", "MD5"})


class AlgorithmPicker(QFrame):
    """Grouped, multi-select algorithm chooser."""

    #: Emitted whenever the set of checked algorithms changes.
    selection_changed = Signal()

    def __init__(self, available: list[str], preselected: list[str] | None = None, parent=None) -> None:
        super().__init__(parent)
        t = current_theme()
        self.setProperty("role", "card")
        self._checkboxes: dict[str, QCheckBox] = {}
        available_set = set(available)
        preselected_set = set(preselected or ["SHA256"])

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 16, 20, 16)
        outer.setSpacing(14)

        header = QHBoxLayout()
        header.setSpacing(t.spacing.sm)
        title = QLabel("Hash Algorithms")
        title.setProperty("role", "h3")
        header.addWidget(title)

        count_label = QLabel(f"{len(available)} available")
        count_label.setProperty("role", "caption")
        header.addWidget(count_label)

        header.addStretch(1)

        select_all = QPushButton("Select All")
        select_all.setProperty("variant", "ghost")
        select_all.clicked.connect(self._select_all)
        deselect_all = QPushButton("Clear")
        deselect_all.setProperty("variant", "ghost")
        deselect_all.clicked.connect(self._deselect_all)
        header.addWidget(select_all)
        header.addWidget(deselect_all)
        outer.addLayout(header)

        # Thin separator.
        sep = QFrame()
        sep.setProperty("role", "separator")
        sep.setFixedHeight(1)
        outer.addWidget(sep)

        grid = QGridLayout()
        grid.setHorizontalSpacing(32)
        grid.setVerticalSpacing(6)
        col = 0
        for family_name, names in _FAMILIES:
            present = [n for n in names if n in available_set]
            if not present:
                continue
            column_widget = self._family_column(family_name, present, preselected_set)
            grid.addWidget(column_widget, 0, col)
            col += 1
        outer.addLayout(grid)

    def _family_column(self, family_name, names, preselected_set) -> QWidget:
        t = current_theme()
        container = QWidget(self)
        box = QVBoxLayout(container)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(t.spacing.xs)
        label = QLabel(family_name)
        label.setProperty("role", "chip")
        box.addWidget(label)
        box.addSpacing(4)
        for name in names:
            btn = QPushButton(name)
            btn.setProperty("role", "algo-chip")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            
            is_rec = name in _RECOMMENDED
            if is_rec:
                btn.setToolTip("Commonly used for forensics")
                
            def _update_text(checked, b=btn, n=name, r=is_rec):
                text = f"✓ {n}" if checked else n
                if r:
                    text += "  ★"
                b.setText(text)

            btn.toggled.connect(_update_text)
            btn.setChecked(name in preselected_set)
            _update_text(name in preselected_set)
            
            btn.toggled.connect(lambda _=0: self.selection_changed.emit())
            self._checkboxes[name] = btn
            box.addWidget(btn)
        box.addStretch(1)
        return container

    def selected_algorithms(self) -> list[str]:
        """Return the checked algorithm names, in registry order."""
        return [name for name, cb in self._checkboxes.items() if cb.isChecked()]

    def set_enabled(self, enabled: bool) -> None:
        """Enable/disable the entire picker (e.g. during a running scan)."""
        for cb in self._checkboxes.values():
            cb.setEnabled(enabled)

    def _select_all(self) -> None:
        for cb in self._checkboxes.values():
            cb.setChecked(True)

    def _deselect_all(self) -> None:
        for cb in self._checkboxes.values():
            cb.setChecked(False)

    def set_selected(self, names: list[str]) -> None:
        """Programmatically check the given algorithms."""
        names_set = set(names)
        for name, cb in self._checkboxes.items():
            cb.setChecked(name in names_set)
