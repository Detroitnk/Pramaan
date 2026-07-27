"""Panels embedded inside the Export Center to configure export sources."""

from __future__ import annotations

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt, Signal, QSortFilterProxyModel, QSize, QEvent
from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QAbstractItemView,
    QWidget,
    QScrollArea
)
from PySide6.QtGui import QFontDatabase

from folderhash.models import HashResult
from app.ui.themes.theme_manager import current_theme
from app.utils.formatters import format_size
from app.models.export_session import ExportSession


class HashResultTableModel(QAbstractTableModel):
    """Highly optimized, read-only or checkable model for HashResult lists."""

    def __init__(self, results: list[HashResult], algorithms: list[str], checkable: bool = False, parent=None):
        super().__init__(parent)
        self._results = list(results)
        self._algorithms = algorithms
        self._checkable = checkable
        self._checked = {i: True for i in range(len(self._results))} if checkable else {}
        
        self._headers = ([""] if checkable else []) + ["File Name", "Relative Path", "Size"] + algorithms

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._results)

    def columnCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._headers)

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole):
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self._headers[section]
        return None

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None

        row = index.row()
        col = index.column()
        res = self._results[row]

        # Offset for accessing data if checkable is true
        data_col = col - 1 if self._checkable else col

        if self._checkable and role == Qt.ItemDataRole.CheckStateRole and col == 0:
            return Qt.CheckState.Checked if self._checked.get(row, False) else Qt.CheckState.Unchecked

        if role == Qt.ItemDataRole.DisplayRole:
            if self._checkable and col == 0:
                return ""
                
            # Duck-typing to support both HashResult (scan) and FileVerifyResult (verify)
            has_record = hasattr(res, "record")
            
            if data_col == 0:
                if has_record:
                    return res.record.relative_path.name
                from pathlib import Path
                return Path(res.path).name if hasattr(res, "path") else "Unknown"
            elif data_col == 1:
                if has_record:
                    return res.record.relative_path.as_posix()
                from pathlib import Path
                return Path(res.path).as_posix() if hasattr(res, "path") else "Unknown"
            elif data_col == 2:
                if has_record:
                    return format_size(res.record.size)
                return "N/A" # Verification doesn't store size
            else:
                algo_idx = data_col - 3
                if 0 <= algo_idx < len(self._algorithms):
                    algo = self._algorithms[algo_idx]
                    if has_record:
                        return res.digests.get(algo, "")
                    else:
                        # For FileVerifyResult
                        actual = getattr(res, "actual_hashes", {}).get(algo, "")
                        expected = getattr(res, "expected_hashes", {}).get(algo, "")
                        return actual or expected or ""
                return ""   
        elif role == Qt.ItemDataRole.FontRole:
            if data_col >= 3:
                font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
                if font.pointSize() <= 0:
                    from PySide6.QtGui import QGuiApplication
                    app_font = QGuiApplication.font()
                    if app_font.pointSize() > 0:
                        font.setPointSize(app_font.pointSize())
                    elif app_font.pixelSize() > 0:
                        font.setPixelSize(app_font.pixelSize())
                    else:
                        font.setPointSize(10)
                return font
                
        return None

    def setData(self, index: QModelIndex, value, role: int = Qt.ItemDataRole.EditRole) -> bool:
        if self._checkable and role == Qt.ItemDataRole.CheckStateRole and index.column() == 0:
            self._checked[index.row()] = (value == Qt.CheckState.Checked.value)
            self.dataChanged.emit(index, index, [Qt.ItemDataRole.CheckStateRole])
            return True
        return False

    def flags(self, index: QModelIndex) -> Qt.ItemFlag:
        flags = super().flags(index)
        if self._checkable and index.column() == 0:
            flags |= Qt.ItemFlag.ItemIsUserCheckable
        return flags

    def get_selected_paths(self) -> set[str]:
        if not self._checkable:
            return {str(r.record.path) for r in self._results}
        return {str(self._results[i].record.path) for i in range(len(self._results)) if self._checked.get(i, False)}

    def set_all_checked(self, checked: bool):
        if not self._checkable:
            return
        self.beginResetModel()
        for i in range(len(self._results)):
            self._checked[i] = checked
        self.endResetModel()

    def update_results(self, new_results: list[HashResult]):
        self.beginResetModel()
        self._results = list(new_results)
        if self._checkable:
            self._checked = {i: True for i in range(len(self._results))}
        self.endResetModel()

    def update_session_data(self, new_results: list[HashResult], algorithms: list[str]):
        self.beginResetModel()
        self._results = list(new_results)
        self._algorithms = algorithms
        self._headers = ([""] if self._checkable else []) + ["File Name", "Relative Path", "Size"] + algorithms
        if self._checkable:
            self._checked = {i: True for i in range(len(self._results))}
        self.endResetModel()


class ResponsiveTableView(QTableView):
    """A QTableView that dynamically sizes its height based on content and available viewport space."""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._scroll_area = None
        self._adjusting = False
        from PySide6.QtWidgets import QSizePolicy
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def showEvent(self, event):
        super().showEvent(event)
        
        if not self._scroll_area:
            parent = self.parentWidget()
            while parent:
                if isinstance(parent, QScrollArea):
                    self._scroll_area = parent
                    self._scroll_area.viewport().installEventFilter(self)
                    break
                parent = parent.parentWidget()
                
        self._update_geometry()

    def adjust_height(self):
        """Alias for _update_geometry for compatibility."""
        self._update_geometry()

    def setModel(self, model):
        old_model = self.model()
        if old_model:
            try:
                old_model.modelReset.disconnect(self.adjust_height)
                old_model.modelReset.disconnect(self._update_geometry)
                old_model.layoutChanged.disconnect(self._update_geometry)
                old_model.rowsInserted.disconnect(self._update_geometry)
                old_model.rowsRemoved.disconnect(self._update_geometry)
            except RuntimeError:
                pass
            
        super().setModel(model)
        
        if model:
            model.modelReset.connect(self._update_geometry)
            model.layoutChanged.connect(self._update_geometry)
            model.rowsInserted.connect(self._update_geometry)
            model.rowsRemoved.connect(self._update_geometry)

        self._update_geometry()

    def eventFilter(self, obj, event):
        if self._scroll_area and obj == self._scroll_area.viewport() and event.type() == QEvent.Type.Resize:
            self._update_geometry()
        return super().eventFilter(obj, event)

    def _update_geometry(self, *args):
        if self._adjusting:
            return
        self._adjusting = True
        try:
            model = self.model()
            if not model:
                return
                
            row_count = model.rowCount()
            row_height = self.verticalHeader().defaultSectionSize() or 24
            header_height = self.horizontalHeader().sizeHint().height() or 30
            content_height = header_height + (max(row_count, 1) * row_height) + 2
            
            # Cap at 10 rows
            max_h = header_height + (10 * row_height) + 2
            
            final_h = min(content_height, max_h)
            if self.maximumHeight() != final_h or self.minimumHeight() != final_h:
                self.setFixedHeight(final_h)
        finally:
            self._adjusting = False

    def sizeHint(self):
        model = self.model()
        if not model:
            return super().sizeHint()
            
        row_count = model.rowCount()
        row_height = self.verticalHeader().defaultSectionSize() or 24
        header_height = self.horizontalHeader().sizeHint().height() or 30
        content_height = header_height + (max(row_count, 1) * row_height) + 2
        
        # Max out at ~10 visible rows as a safe default sizeHint
        max_h = header_height + (10 * row_height) + 2
        return QSize(super().sizeHint().width(), min(content_height, max_h))

    def minimumSizeHint(self):
        row_height = self.verticalHeader().defaultSectionSize() or 24
        header_height = self.horizontalHeader().sizeHint().height() or 30
        return QSize(0, header_height + (2 * row_height) + 2)


def _create_preview_table(model: QAbstractTableModel, checkable: bool = False) -> QTableView:
    """Helper to create a standardized, performant preview table."""
    table = ResponsiveTableView()
    table.setModel(model)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.verticalHeader().hide()
    table.setAlternatingRowColors(True)
    table.setShowGrid(False)

    header_view = table.horizontalHeader()
    
    if checkable:
        header_view.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        header_view.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        table.setColumnWidth(0, 40)
        table.setColumnWidth(1, 200)
        table.setColumnWidth(3, 80)
    else:
        header_view.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        header_view.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        table.setColumnWidth(0, 200)
        table.setColumnWidth(2, 80)
        
    return table


class EntireScanPanel(QWidget):
    """Panel displaying a preview of the entire scan."""
    def __init__(self, session: ExportSession, parent=None):
        super().__init__(parent)
        t = current_theme()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(t.spacing.sm)
        
        algorithms = list(session.scan_session.algorithms)
        self._model = HashResultTableModel(session.scan_session.results, algorithms, checkable=False, parent=self)
        self.table = _create_preview_table(self._model, checkable=False)
        layout.addWidget(self.table)
        
        self._summary = QLabel(f"Exporting all {len(session.scan_session.results):,} files.")
        self._summary.setProperty("role", "muted")
        layout.addWidget(self._summary)

    def update_session(self, session: ExportSession) -> None:
        algorithms = list(session.scan_session.algorithms)
        self._model.update_session_data(session.scan_session.results, algorithms)
        self._summary.setText(f"Exporting all {len(session.scan_session.results):,} files.")


class DuplicateAnalysisPanel(QWidget):
    """Panel displaying a preview of the duplicate analysis."""
    def __init__(self, session: ExportSession, parent=None):
        super().__init__(parent)
        t = current_theme()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(t.spacing.sm)
        
        algorithms = list(session.scan_session.algorithms)
        
        duplicate_results = []
        if session.scan_session.duplicate_analysis:
            for group in session.scan_session.duplicate_analysis.duplicate_groups:
                duplicate_results.extend(group.files)
                
        self._model = HashResultTableModel(duplicate_results, algorithms, checkable=False, parent=self)
        self.table = _create_preview_table(self._model, checkable=False)
        layout.addWidget(self.table)
        
        groups_count = len(session.scan_session.duplicate_analysis.duplicate_groups) if session.scan_session.duplicate_analysis else 0
        self._summary = QLabel(f"Exporting {groups_count:,} duplicate groups ({len(duplicate_results):,} files total).")
        self._summary.setProperty("role", "muted")
        layout.addWidget(self._summary)

    def update_session(self, session: ExportSession) -> None:
        algorithms = list(session.scan_session.algorithms)
        duplicate_results = []
        if session.scan_session.duplicate_analysis:
            for group in session.scan_session.duplicate_analysis.duplicate_groups:
                duplicate_results.extend(group.files)
                
        self._model.update_session_data(duplicate_results, algorithms)
        groups_count = len(session.scan_session.duplicate_analysis.duplicate_groups) if session.scan_session.duplicate_analysis else 0
        self._summary.setText(f"Exporting {groups_count:,} duplicate groups ({len(duplicate_results):,} files total).")


class SelectedFilesPanel(QWidget):
    """Panel to check/uncheck files before export."""
    selection_changed = Signal()

    def __init__(self, session: ExportSession, parent=None):
        super().__init__(parent)
        self._session = session
        
        algorithms = list(session.scan_session.algorithms)
        self._model = HashResultTableModel(session.scan_session.results, algorithms, checkable=True, parent=self)
        self._model.dataChanged.connect(self._on_model_changed)
        
        self._build_ui()
        
    def _build_ui(self):
        t = current_theme()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(t.spacing.sm)

        # Header actions
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)

        sel_all_btn = QPushButton("Select All")
        sel_all_btn.setProperty("variant", "ghost")
        sel_all_btn.clicked.connect(lambda: self._model.set_all_checked(True))
        sel_all_btn.clicked.connect(self._on_model_changed)
        header.addWidget(sel_all_btn)

        clear_btn = QPushButton("Clear Selection")
        clear_btn.setProperty("variant", "ghost")
        clear_btn.clicked.connect(lambda: self._model.set_all_checked(False))
        clear_btn.clicked.connect(self._on_model_changed)
        header.addWidget(clear_btn)
        
        header.addStretch()

        self._search = QLineEdit()
        self._search.setPlaceholderText("Search Files...")
        self._search.setMaximumWidth(200)
        self._search.textChanged.connect(self._on_search)
        header.addWidget(self._search)

        layout.addLayout(header)

        # Table with Proxy for searching
        self._proxy = QSortFilterProxyModel(self)
        self._proxy.setSourceModel(self._model)
        self._proxy.setFilterKeyColumn(-1) # Filter on all columns
        self._proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        
        self.table = _create_preview_table(self._proxy, checkable=True)
        layout.addWidget(self.table)
        
    def _on_search(self, text: str):
        self._proxy.setFilterRegularExpression(text)
        
    def _on_model_changed(self, *args):
        self._session.selected_files = self._model.get_selected_paths()
        self.selection_changed.emit()

    def update_session(self, session: ExportSession) -> None:
        self._session = session
        algorithms = list(session.scan_session.algorithms)
        self._model.update_session_data(session.scan_session.results, algorithms)
        self._on_search(self._search.text())


class FilterPanel(QWidget):
    """Panel to configure string filtering with a live preview."""
    filter_changed = Signal()
    
    def __init__(self, session: ExportSession, parent=None):
        super().__init__(parent)
        self._session = session
        
        algorithms = list(session.scan_session.algorithms)
        self._model = HashResultTableModel(session.scan_session.results, algorithms, checkable=False, parent=self)
        self._proxy = QSortFilterProxyModel(self)
        self._proxy.setSourceModel(self._model)
        self._proxy.setFilterKeyColumn(-1)
        self._proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        
        self._build_ui()
        
    def _build_ui(self):
        t = current_theme()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(t.spacing.sm)

        header = QHBoxLayout()
        header.addWidget(QLabel("Search / Filter:"))
        self._search = QLineEdit()
        self._search.setPlaceholderText("Type to filter files by path or hash...")
        self._search.textChanged.connect(self._on_text_changed)
        header.addWidget(self._search)
        layout.addLayout(header)
        
        self.table = _create_preview_table(self._proxy, checkable=False)
        layout.addWidget(self.table)
        
        self.empty_label = QLabel("No matching files.")
        self.empty_label.setProperty("role", "muted")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.hide()
        layout.addWidget(self.empty_label)
        
    def _on_text_changed(self, text: str):
        self._session.filter_text = text
        self._proxy.setFilterRegularExpression(text)
        
        has_matches = self._proxy.rowCount() > 0
        self.table.setVisible(has_matches)
        self.empty_label.setVisible(not has_matches)
        
        self.filter_changed.emit()

    def update_session(self, session: ExportSession) -> None:
        self._session = session
        algorithms = list(session.scan_session.algorithms)
        self._model.update_session_data(session.scan_session.results, algorithms)
        self._on_text_changed(self._search.text())
        
        
class DuplicateGroupPanel(QWidget):
    """Panel to select a specific duplicate group, with integrated preview."""
    group_selected = Signal()
    
    def __init__(self, session: ExportSession, parent=None):
        super().__init__(parent)
        self._session = session
        self._algorithms = list(session.scan_session.algorithms)
        self._model = HashResultTableModel([], self._algorithms, checkable=False, parent=self)
        self._build_ui()
        
    def _build_ui(self):
        t = current_theme()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(t.spacing.md)
        
        # Left side: Group list
        left_layout = QVBoxLayout()
        left_layout.addWidget(QLabel("Select Group:"))
        self.list = QListWidget()
        self.list.setMinimumWidth(200)
        self.list.setMaximumWidth(250)
        
        self._groups_dict = {}
        if self._session.scan_session.duplicate_analysis:
            groups = self._session.scan_session.duplicate_analysis.duplicate_groups
            for i, group in enumerate(groups, 1):
                item = QListWidgetItem(f"Group {i} — {len(group.files)} Files")
                item.setData(Qt.ItemDataRole.UserRole, group.digest)
                self.list.addItem(item)
                self._groups_dict[group.digest] = group.files
                
        self.list.itemSelectionChanged.connect(self._on_selection)
        left_layout.addWidget(self.list)
        layout.addLayout(left_layout)
        
        # Right side: Files preview
        right_layout = QVBoxLayout()
        right_layout.addWidget(QLabel("Group Files:"))
        self.table = _create_preview_table(self._model, checkable=False)
        right_layout.addWidget(self.table)
        
        self.empty_label = QLabel("Select a group to preview files.")
        self.empty_label.setProperty("role", "muted")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right_layout.addWidget(self.empty_label)
        self.table.hide()
        
        right_layout.addStretch()
        
        layout.addLayout(right_layout)
        
    def _on_selection(self):
        selected = self.list.selectedItems()
        if selected:
            group_id = selected[0].data(Qt.ItemDataRole.UserRole)
            self._session.selected_group_id = group_id
            
            # Update preview table
            files = self._groups_dict.get(group_id, [])
            self._model.update_results(files)
            
            self.empty_label.hide()
            self.table.show()
            self.group_selected.emit()
        else:
            self.table.hide()
            self.empty_label.show()

    def update_session(self, session: ExportSession) -> None:
        self._session = session
        self._algorithms = list(session.scan_session.algorithms)
        self._model.update_session_data([], self._algorithms)
        
        self.list.clear()
        self._groups_dict.clear()
        
        if self._session.scan_session.duplicate_analysis:
            groups = self._session.scan_session.duplicate_analysis.duplicate_groups
            for i, group in enumerate(groups, 1):
                item = QListWidgetItem(f"Group {i} — {len(group.files)} Files")
                item.setData(Qt.ItemDataRole.UserRole, group.digest)
                self.list.addItem(item)
                self._groups_dict[group.digest] = group.files
                
        self.table.hide()
        self.empty_label.show()

