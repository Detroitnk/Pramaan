"""Results data table.

Displays scan results in the exact columns required by the project brief:
File Name, Relative Path, Size, Selected Hash, Status. Built on a
:class:`QAbstractTableModel` + :class:`QTableView` so rendering stays virtual
(only visible rows are painted), which scales to large scans per
``.ai-docs/PERFORMANCE_GUIDE.md``.

The table consumes the engine's :class:`~folderhash.models.HashResult` objects
directly -- it never recomputes anything. Sizes and statuses are formatted for
display only.

v1.1.0 additions:
- Professional hash column sizing (responsive, ~5-6 full hashes visible)
- Context menu (Copy Hash / File Name / Relative Path / Absolute Path)
- Double-click opens Hash Details dialog
"""

from __future__ import annotations

from PySide6.QtCore import (
    QAbstractTableModel,
    QEvent,
    QModelIndex,
    QRect,
    QSize,
    QSortFilterProxyModel,
    Qt,
    Signal,
)
from PySide6.QtGui import QAction, QFont, QFontDatabase, QGuiApplication, QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QSizePolicy,
    QStyle,
    QStyleOptionViewItem,
    QStyledItemDelegate,
    QTableView,
    QVBoxLayout,
)

from folderhash.models import FileStatus, HashResult

from app.ui.icons import make_icon
from app.ui.themes.theme_manager import current_theme
from app.utils.formatters import (
    format_digests_tooltip,
    format_size,
    format_status_color,
    format_status_label,
)

#: Column indices.
COL_NAME = 0
COL_PATH = 1
COL_SIZE = 2

class ResultsModel(QAbstractTableModel):
    """Table model over a list of :class:`HashResult` with dynamic hash columns."""

    def __init__(self, algorithms: list[str] | None = None, parent=None) -> None:
        super().__init__(parent)
        self._results: list[HashResult] = []
        self._algorithms = algorithms or []
        self._rebuild_headers()

    def _rebuild_headers(self):
        self._headers = ["File Name", "Relative Path", "Size"] + self._algorithms + ["Status"]

    # -- Population -----------------------------------------------------------
    def set_results(self, results: list[HashResult], algorithms: list[str]) -> None:
        """Replace all rows with a new result set."""
        self.beginResetModel()
        self._results = list(results)
        self._algorithms = algorithms
        self._rebuild_headers()
        self.endResetModel()

    def clear(self) -> None:
        """Remove all rows."""
        self.beginResetModel()
        self._results = []
        self.endResetModel()

    def result_at(self, row: int) -> HashResult | None:
        """Return the HashResult at the given row, or None."""
        if 0 <= row < len(self._results):
            return self._results[row]
        return None

    @property
    def primary_algorithm(self) -> str:
        return self._algorithms[0] if self._algorithms else ""

    # -- Qt model interface ---------------------------------------------------
    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self._results)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        return 0 if parent.isValid() else len(self._headers)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
            
        row = index.row()
        col = index.column()
        result = self._results[row]
        record = result.record

        if role == Qt.ItemDataRole.DisplayRole:
            if col == 0:
                return record.relative_path.name
            elif col == 1:
                return record.relative_path.as_posix()
            elif col == 2:
                return format_size(record.size)
            elif 3 <= col < 3 + len(self._algorithms):
                if result.status is not FileStatus.HASHED:
                    return "--"
                algo = self._algorithms[col - 3]
                return result.digests.get(algo, "--")
            elif col == 3 + len(self._algorithms):
                return format_status_label(result.status)

        elif role == Qt.ItemDataRole.ToolTipRole:
            if 3 <= col < 3 + len(self._algorithms):
                return format_digests_tooltip(result.digests)
            elif col == 3 + len(self._algorithms):
                if result.status == FileStatus.ERROR:
                    return result.error
            elif col == 1:
                return str(record.path)

        elif role == Qt.ItemDataRole.ForegroundRole:
            if col == 3 + len(self._algorithms):
                return format_status_color(result.status)
            if col >= 3 and col < 3 + len(self._algorithms) and not result.digests.get(self._algorithms[col - 3]):
                return QGuiApplication.palette().text().color()

        elif role == Qt.ItemDataRole.TextAlignmentRole:
            if col == 2:
                return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            return int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            
        elif role == Qt.ItemDataRole.FontRole:
            if 3 <= col < 3 + len(self._algorithms):
                font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
                if font.pointSize() <= 0:
                    app_font = QGuiApplication.font()
                    if app_font.pointSize() > 0:
                        font.setPointSize(app_font.pointSize())
                    elif app_font.pixelSize() > 0:
                        font.setPixelSize(app_font.pixelSize())
                    else:
                        font.setPointSize(10) # Safe fallback
                return font

        return None

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole):  # noqa: N802
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            if 0 <= section < len(self._headers):
                return self._headers[section]
        return None


class _ResultsTableView(QTableView):
    def wheelEvent(self, event):
        super().wheelEvent(event)
        # Prevent mouse wheel scrolling from bubbling up to QScrollArea
        # when the mouse is over the table viewport.
        event.accept()

    def keyPressEvent(self, event):
        if event.matches(QKeySequence.StandardKey.Copy):
            self.copy_selection()
            event.accept()
        else:
            super().keyPressEvent(event)

    def copy_selection(self):
        selection = self.selectionModel()
        if not selection or not selection.hasSelection():
            return
            
        indexes = selection.selectedIndexes()
        if not indexes:
            return
            
        # Group by row, sort by row and column
        rows = {}
        for idx in indexes:
            rows.setdefault(idx.row(), []).append(idx)
            
        text = ""
        for row in sorted(rows.keys()):
            cols = sorted(rows[row], key=lambda i: i.column())
            text += "\t".join(str(idx.data()) for idx in cols) + "\n"
            
        from PySide6.QtGui import QGuiApplication
        QGuiApplication.clipboard().setText(text.strip())
        
        # We need to tell the parent (DataTable) to emit a toast message.
        parent = self.parent()
        while parent and not isinstance(parent, DataTable):
            parent = parent.parent()
        if parent:
            parent.text_copied.emit("Rows copied to clipboard")


class _CopyDelegate(QStyledItemDelegate):
    def __init__(self, parent=None):
        super().__init__(parent)
        t = current_theme()
        self._icon_pixmap = make_icon("copy", tone="muted", size=t.sizing.icon_sm).pixmap(t.sizing.icon_sm, t.sizing.icon_sm)

    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        if option.state & QStyle.State_MouseOver:
            painter.save()
            rect = option.rect
            icon_rect = QRect(rect.right() - 24, rect.top() + (rect.height() - 14) // 2, 14, 14)
            painter.drawPixmap(icon_rect, self._icon_pixmap)
            painter.restore()

    def editorEvent(self, event, model, option, index):
        if event.type() == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
            if option.state & QStyle.State_MouseOver:
                rect = option.rect
                icon_rect = QRect(rect.right() - 24, rect.top() + (rect.height() - 14) // 2, 14, 14)
                if icon_rect.contains(event.position().toPoint()):
                    text = str(index.data())
                    QGuiApplication.clipboard().setText(text)
                    parent = self.parent()
                    while parent and not isinstance(parent, DataTable):
                        parent = parent.parent()
                    if parent:
                        parent.text_copied.emit("Copied to clipboard")
                    return True
        return super().editorEvent(event, model, option, index)


class DataTable(QFrame):
    """A searchable, sortable results table with context menu and details."""

    #: Emitted when a user action copies text (description for toast).
    text_copied = Signal(str)
    #: Emitted when user double-clicks a row, carrying the HashResult.
    details_requested = Signal(object)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        t = current_theme()
        self.setProperty("role", "card")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        # Ensure at least ~10 rows are visible (row height ~30px + header ~30px + search row ~45px)
        self.setMinimumHeight(400)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Search header row inside card.
        search_row = QHBoxLayout()
        search_row.setContentsMargins(t.spacing.lg, t.spacing.md, t.spacing.lg, t.spacing.md)
        search_row.setSpacing(t.spacing.sm)

        search_icon = QLabel()
        search_icon.setPixmap(make_icon("search", tone="muted", size=t.sizing.icon_md).pixmap(t.sizing.icon_md, t.sizing.icon_md))
        search_row.addWidget(search_icon)

        self._search = QLineEdit()
        self._search.setPlaceholderText("Filter results by name, path, or hash...")
        self._search.setClearButtonEnabled(True)
        self._search.setStyleSheet("border: none; background: transparent; padding: 4px 0;")
        search_row.addWidget(self._search, 1)

        self._row_count_label = QLabel("")
        self._row_count_label.setProperty("role", "caption")
        search_row.addWidget(self._row_count_label)

        layout.addLayout(search_row)

        # Hairline separator.
        sep = QFrame()
        sep.setProperty("role", "separator")
        sep.setFixedHeight(1)
        layout.addWidget(sep)

        # Table.
        self._model = ResultsModel()
        self._proxy = QSortFilterProxyModel(self)
        self._proxy.setSourceModel(self._model)
        self._proxy.setFilterKeyColumn(-1)  # search across all columns
        self._proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._search.textChanged.connect(self._on_filter_changed)

        self._view = _ResultsTableView()
        self._view.setModel(self._proxy)
        self._view.setSortingEnabled(True)
        self._view.setAlternatingRowColors(False)
        self._view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._view.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self._view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._view.verticalHeader().setVisible(False)
        self._view.setShowGrid(False)

        # Enable horizontal scrolling (M4.2.3)
        self._view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        # Enable hover tracking for the copy delegate
        self._view.setMouseTracking(True)
        self._copy_delegate = _CopyDelegate(self)
        self._view.setItemDelegate(self._copy_delegate)

        # Basic font / layout
        self._view.setWordWrap(False)

        # Context menu.
        self._view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._view.customContextMenuRequested.connect(self._show_context_menu)

        # Double-click for details.
        self._view.doubleClicked.connect(self._on_double_click)

        layout.addWidget(self._view)

    def _on_filter_changed(self, text: str) -> None:
        self._proxy.setFilterFixedString(text)
        self._update_count_label()

    def _update_count_label(self) -> None:
        total = self._model.rowCount()
        shown = self._proxy.rowCount()
        if total == 0:
            self._row_count_label.setText("")
        elif shown == total:
            self._row_count_label.setText(f"{total:,} results")
        else:
            self._row_count_label.setText(f"{shown:,} of {total:,}")

    def set_results(self, results: list[HashResult], algorithms: list[str]) -> None:
        """Load results into the table."""
        self._model.set_results(results, algorithms)
        
        # Configure columns dynamically
        header = self._view.horizontalHeader()
        header.setStretchLastSection(False)
        
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive) # Name
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)     # Path
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents) # Size
        self._view.setColumnWidth(0, 200)
        
        # Algorithms
        for i in range(len(algorithms)):
            col = 3 + i
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.Interactive)
            self._view.setColumnWidth(col, max(120, min(520, 520 // len(algorithms))))
            
        # Status
        status_col = 3 + len(algorithms)
        header.setSectionResizeMode(status_col, QHeaderView.ResizeMode.ResizeToContents)
        
        self._update_count_label()

    def clear(self) -> None:
        """Remove all rows and clear the search box."""
        self._model.clear()
        self._search.clear()
        self._row_count_label.setText("")

    def row_count(self) -> int:
        """Number of rows currently in the model (pre-filter)."""
        return self._model.rowCount()

    def selected_results(self) -> list[HashResult]:
        """Return the HashResult objects for currently selected rows.

        Resolves selection through the proxy model to source model rows.
        Used by the Export Center to export selected files (v1.1.0 M4.1).
        """
        results: list[HashResult] = []
        selection = self._view.selectionModel()
        if selection is None:
            return results
        for proxy_index in selection.selectedRows():
            source_index = self._proxy.mapToSource(proxy_index)
            result = self._model.result_at(source_index.row())
            if result is not None:
                results.append(result)
        return results

    def filtered_results(self) -> list[HashResult]:
        """Return all HashResult objects currently visible after filtering.

        Iterates the proxy model (post-filter) rows and maps back to source.
        Used by the Export Center to export filtered results (v1.1.0 M4.1).
        """
        results: list[HashResult] = []
        for row in range(self._proxy.rowCount()):
            proxy_index = self._proxy.index(row, 0)
            source_index = self._proxy.mapToSource(proxy_index)
            result = self._model.result_at(source_index.row())
            if result is not None:
                results.append(result)
        return results

    # -- Context menu ---------------------------------------------------------
    def _result_at_pos(self, pos) -> HashResult | None:
        """Resolve the HashResult under the cursor position."""
        proxy_index = self._view.indexAt(pos)
        if not proxy_index.isValid():
            return None
        source_index = self._proxy.mapToSource(proxy_index)
        return self._model.result_at(source_index.row())

    def _show_context_menu(self, pos) -> None:
        """Display professional context menu with copy actions."""
        t = current_theme()
        result = self._result_at_pos(pos)
        if result is None:
            return

        menu = QMenu(self._view)
        record = result.record

        # Copy Hash.
        if result.digests:
            primary = self._model.primary_algorithm
            digest = result.digests.get(primary, next(iter(result.digests.values()), ""))
            copy_hash = QAction(f"Copy {primary} Hash", menu)
            copy_hash.setIcon(make_icon("hash", tone="primary", size=t.sizing.icon_md))
            copy_hash.triggered.connect(lambda: self._copy_and_emit(digest, f"{primary} hash copied"))
            menu.addAction(copy_hash)

            # If multiple algorithms, add submenu and "Copy All Hashes"
            if len(result.digests) > 1:
                sub = menu.addMenu("Copy Other Hash")
                for algo, dig in result.digests.items():
                    if algo == primary:
                        continue
                    action = QAction(algo, sub)
                    action.triggered.connect(
                        lambda checked=False, d=dig, a=algo: self._copy_and_emit(d, f"{a} hash copied")
                    )
                    sub.addAction(action)
                    
                copy_all_hashes = QAction("Copy All Hashes", menu)
                copy_all_hashes.triggered.connect(
                    lambda: self._copy_and_emit(
                        ", ".join(f"{a}: {d}" for a, d in result.digests.items()), 
                        "All hashes copied"
                    )
                )
                menu.addAction(copy_all_hashes)

            menu.addSeparator()

        # Copy File Name.
        copy_name = QAction("Copy File Name", menu)
        copy_name.triggered.connect(
            lambda: self._copy_and_emit(record.relative_path.name, "File name copied")
        )
        menu.addAction(copy_name)

        # Copy Relative Path.
        copy_rel = QAction("Copy Relative Path", menu)
        copy_rel.triggered.connect(
            lambda: self._copy_and_emit(record.relative_path.as_posix(), "Relative path copied")
        )
        menu.addAction(copy_rel)

        # Copy Absolute Path.
        copy_abs = QAction("Copy Absolute Path", menu)
        copy_abs.triggered.connect(
            lambda: self._copy_and_emit(str(record.path), "Absolute path copied")
        )
        menu.addAction(copy_abs)

        menu.addSeparator()

        # Copy Entire Row.
        copy_row = QAction("Copy Entire Row", menu)
        def _do_copy_row():
            # Get the source row index
            proxy_idx = self._view.indexAt(pos)
            if proxy_idx.isValid():
                row = proxy_idx.row()
                cols = [str(self._proxy.index(row, c).data()) for c in range(self._proxy.columnCount())]
                self._copy_and_emit("\t".join(cols), "Row copied")
                
        copy_row.triggered.connect(_do_copy_row)
        menu.addAction(copy_row)

        menu.addSeparator()

        # View Details.
        details = QAction("View Hash Details...", menu)
        details.setIcon(make_icon("info", tone="primary", size=t.sizing.icon_md))
        details.triggered.connect(lambda: self.details_requested.emit(result))
        menu.addAction(details)

        menu.exec(self._view.viewport().mapToGlobal(pos))

    def _copy_and_emit(self, text: str, description: str) -> None:
        """Copy text to clipboard and emit text_copied signal."""
        QGuiApplication.clipboard().setText(text)
        self.text_copied.emit(description)

    # -- Double-click ---------------------------------------------------------
    def _on_double_click(self, proxy_index: QModelIndex) -> None:
        """Copy hash on double-click, or open Hash Details otherwise."""
        if not proxy_index.isValid():
            return
            
        col = proxy_index.column()
        # If it's a hash column, copy directly
        if 3 <= col < 3 + len(self._model._algorithms):
            text = str(proxy_index.data())
            if text and text != "--":
                self._copy_and_emit(text, "Hash copied to clipboard")
            return
            
        source_index = self._proxy.mapToSource(proxy_index)
        result = self._model.result_at(source_index.row())
        if result is not None:
            self.details_requested.emit(result)
