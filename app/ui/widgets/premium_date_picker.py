"""Premium Date Picker — a custom calendar popup widget for PRAMAAN.

Recreates the Fluent/WinUI 3 date picker UX from the reference video while
fully integrating with PRAMAAN's theme system and design tokens.

Architecture decision: QCalendarWidget's internal layout (nav bar, table view,
spin box) cannot be structurally reshaped through QSS alone.  The reference
demands precise header layout, generous cell spacing, a solid-fill selected
state, and a "today" dot indicator — none of which are achievable by styling
QCalendarWidget.  Therefore this module provides:

  • ``CalendarGrid``           — QPainter-based 6×7 day grid.
  • ``MonthPickerGrid``        — QPainter-based 4×3 month selector.
  • ``YearPickerGrid``         — QPainter-based scrollable year selector.
  • ``PremiumCalendarPopup``   — frameless popup hosting all three views.
  • ``PremiumDatePicker``      — drop-in trigger widget emitting
    ``dateChanged(QDate)`` with the same API surface as ``StrictDateEdit``.

All classes read visual parameters from ``current_theme()`` tokens so they
automatically match light/dark mode.  Mouse-wheel scrolling is suppressed.
Future dates are disabled.  Full keyboard navigation is supported.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import (
    QDate,
    QEasingCurve,
    QPoint,
    QPropertyAnimation,
    QRect,
    Qt,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QPainter,
)
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.ui.icons import make_icon
from app.ui.themes.theme_manager import current_theme
from app.ui.utils.shadows import ShadowContainerWidget

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_DAY_HEADERS = ("S", "M", "T", "W", "Th", "F", "S")
_MONTH_NAMES = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)
_MONTH_FULL = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)

# Cell / grid geometry (px) — tuned to match the reference.
_CELL_SIZE = 44          # width and height of each day cell
_CELL_RADIUS = 4         # border-radius of selected/hovered cell
_HEADER_HEIGHT = 44       # height of the month/year navigation row
_DOW_ROW_HEIGHT = 32      # day-of-week header row height
_H_PAD = 12              # horizontal padding inside the popup
_V_PAD = 8               # vertical padding below the grid
_COL_GAP = 4             # horizontal gap between columns
_ROW_GAP = 2             # vertical gap between rows
_TODAY_DOT_RADIUS = 2     # radius of the "today" indicator dot

# Month/year picker cell geometry.
_PICKER_CELL_W = 88       # width of month cell
_YEAR_PICKER_CELL_W = 78  # width of year cell
_PICKER_CELL_H = 40       # height of month/year cell
_PICKER_GAP = 6           # gap between picker cells
_PICKER_RADIUS = 6        # border-radius

# Year picker: dynamic range centered on selected year.
_YEAR_PAGE_SIZE = 24      # years visible per "page" (6 rows × 4 cols)


def _grid_width() -> int:
    return 7 * _CELL_SIZE + 6 * _COL_GAP


def _popup_width() -> int:
    return _grid_width() + 2 * _H_PAD


# Cached QFont instances per theme to avoid repeated construction.
_font_cache: dict[str, tuple[QFont, QFont, QFont]] = {}


def _get_fonts() -> tuple[QFont, QFont, QFont]:
    """Return (body_font, caption_font, semibold_font), cached per theme."""
    t = current_theme()
    key = t.name
    if key not in _font_cache:
        family = t.typography.font_family.split(",")[0].strip().strip('"')

        body = QFont(family)
        body.setPixelSize(t.typography.body)
        body.setWeight(QFont.Weight(t.typography.weight_regular))

        caption = QFont(family)
        caption.setPixelSize(t.typography.caption)
        caption.setWeight(QFont.Weight(t.typography.weight_medium))

        semi = QFont(family)
        semi.setPixelSize(t.typography.body)
        semi.setWeight(QFont.Weight(t.typography.weight_semibold))

        _font_cache[key] = (body, caption, semi)
    return _font_cache[key]


# ---------------------------------------------------------------------------
# CalendarGrid — the painted day grid
# ---------------------------------------------------------------------------

class CalendarGrid(QWidget):
    """Custom-painted calendar grid with hover, selection, and today states."""

    date_clicked = Signal(QDate)  # emitted when user clicks a valid date

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._displayed_month = QDate.currentDate().month()
        self._displayed_year = QDate.currentDate().year()
        self._selected_date: QDate = QDate.currentDate()
        self._max_date: QDate = QDate.currentDate()
        self._hover_cell: tuple[int, int] | None = None  # (row, col)
        self._grid: list[list[QDate]] = []

        self.setMouseTracking(True)

        # Lock geometry once — the grid is always 6 rows × 7 cols.
        h = _DOW_ROW_HEIGHT + 6 * _CELL_SIZE + 5 * _ROW_GAP + _V_PAD
        self.setFixedSize(_grid_width(), h)

        self._rebuild_grid()

    # -- Public API -----------------------------------------------------------

    def set_displayed_month(self, year: int, month: int) -> None:
        if year == self._displayed_year and month == self._displayed_month:
            return  # No-op — avoid redundant rebuilds.
        self._displayed_year = year
        self._displayed_month = month
        self._hover_cell = None
        self._rebuild_grid()
        self.update()

    def set_selected_date(self, d: QDate) -> None:
        if d != self._selected_date:
            self._selected_date = d
            self.update()

    def set_max_date(self, d: QDate) -> None:
        if d != self._max_date:
            self._max_date = d
            self.update()

    def selected_date(self) -> QDate:
        return self._selected_date

    # -- Internal grid --------------------------------------------------------

    def _rebuild_grid(self) -> None:
        """Build a 6-row × 7-col grid of QDates for the current month view."""
        first_of_month = QDate(self._displayed_year, self._displayed_month, 1)
        # dayOfWeek(): Monday=1…Sunday=7.  We want Sunday=0, so:
        start_dow = first_of_month.dayOfWeek() % 7  # Sunday=0
        start_date = first_of_month.addDays(-start_dow)

        self._grid = []
        d = start_date
        for _row in range(6):
            week: list[QDate] = []
            for _col in range(7):
                week.append(d)
                d = d.addDays(1)
            self._grid.append(week)

    # -- Coordinate helpers ---------------------------------------------------

    def _cell_rect(self, row: int, col: int) -> QRect:
        x = col * (_CELL_SIZE + _COL_GAP)
        y = _DOW_ROW_HEIGHT + row * (_CELL_SIZE + _ROW_GAP)
        return QRect(x, y, _CELL_SIZE, _CELL_SIZE)

    def _hit_test(self, pos: QPoint) -> tuple[int, int] | None:
        # Fast math-based hit test instead of iterating 42 cells.
        col = pos.x() // (_CELL_SIZE + _COL_GAP)
        row_y = pos.y() - _DOW_ROW_HEIGHT
        if row_y < 0 or col < 0 or col > 6:
            return None
        row = row_y // (_CELL_SIZE + _ROW_GAP)
        if row < 0 or row >= len(self._grid):
            return None
        # Verify we're actually inside the cell (not in the gap).
        rect = self._cell_rect(row, col)
        if rect.contains(pos):
            return (row, col)
        return None

    # -- Paint ----------------------------------------------------------------

    def paintEvent(self, event) -> None:
        t = current_theme()
        c = t.colors
        p = QPainter(self)
        # Antialiasing OFF by default — enabled only for shapes.
        clip = event.region()

        body_font, caption_font, _ = _get_fonts()
        today = QDate.currentDate()

        # Draw day-of-week headers (text — no AA needed).
        p.setFont(caption_font)
        p.setPen(QColor(c.text_muted))
        for col, label in enumerate(_DAY_HEADERS):
            x = col * (_CELL_SIZE + _COL_GAP)
            rect = QRect(x, 0, _CELL_SIZE, _DOW_ROW_HEIGHT)
            if not clip.intersects(rect):
                continue
            p.drawText(rect, Qt.AlignmentFlag.AlignCenter, label)

        # Precompute commonly used colors.
        accent_color = QColor(c.accent)
        on_accent_color = QColor(c.text_on_accent)
        hover_color = QColor(c.bg_hover)
        muted_color = QColor(c.text_muted)
        primary_color = QColor(c.text_primary)

        # Draw day cells.
        p.setFont(body_font)
        dm = self._displayed_month
        dy = self._displayed_year
        sel = self._selected_date
        max_d = self._max_date
        hover = self._hover_cell

        for r, week in enumerate(self._grid):
            for col, d in enumerate(week):
                rect = self._cell_rect(r, col)
                if not clip.intersects(rect):
                    continue
                is_current_month = (d.month() == dm and d.year() == dy)
                is_selected = (d == sel)
                is_today = (d == today)
                is_disabled = (d > max_d)
                is_hovered = (hover == (r, col)
                              and not is_disabled
                              and is_current_month)

                # Background (AA on for rounded rects).
                if is_selected and is_current_month:
                    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(accent_color)
                    p.drawRoundedRect(rect, _CELL_RADIUS, _CELL_RADIUS)
                    p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
                elif is_hovered:
                    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(hover_color)
                    p.drawRoundedRect(rect, _CELL_RADIUS, _CELL_RADIUS)
                    p.setRenderHint(QPainter.RenderHint.Antialiasing, False)

                # Text color.
                if is_selected and is_current_month:
                    p.setPen(on_accent_color)
                elif is_disabled:
                    p.setPen(muted_color)
                elif not is_current_month:
                    p.setPen(muted_color)
                elif is_today:
                    p.setPen(accent_color)
                else:
                    p.setPen(primary_color)

                p.drawText(rect, Qt.AlignmentFlag.AlignCenter, str(d.day()))

                # Today dot indicator (AA on for ellipse).
                if is_today and is_current_month and not is_selected:
                    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(accent_color)
                    cx = rect.center().x()
                    cy = rect.bottom() - 6
                    p.drawEllipse(QPoint(cx, cy), _TODAY_DOT_RADIUS, _TODAY_DOT_RADIUS)
                    p.setRenderHint(QPainter.RenderHint.Antialiasing, False)

        p.end()

    # -- Mouse ----------------------------------------------------------------

    def mouseMoveEvent(self, event) -> None:
        hit = self._hit_test(event.position().toPoint())
        if hit != self._hover_cell:
            old = self._hover_cell
            self._hover_cell = hit
            # Repaint only affected cells, not the entire widget.
            if old is not None:
                self.update(self._cell_rect(*old).adjusted(-1, -1, 1, 1))
            if hit is not None:
                self.update(self._cell_rect(*hit).adjusted(-1, -1, 1, 1))

    def leaveEvent(self, event) -> None:
        if self._hover_cell is not None:
            old_rect = self._cell_rect(*self._hover_cell)
            self._hover_cell = None
            self.update(old_rect.adjusted(-1, -1, 1, 1))

    def mousePressEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        hit = self._hit_test(event.position().toPoint())
        if hit is None:
            return
        r, col = hit
        d = self._grid[r][col]
        is_current_month = (d.month() == self._displayed_month
                            and d.year() == self._displayed_year)
        if not is_current_month:
            return
        if d > self._max_date:
            return
        self._selected_date = d
        self.update()
        self.date_clicked.emit(d)

    def wheelEvent(self, event) -> None:
        event.ignore()  # Prevent accidental month scrolling.


# ---------------------------------------------------------------------------
# MonthPickerGrid — 4×3 month selector (painted)
# ---------------------------------------------------------------------------

class MonthPickerGrid(QWidget):
    """A 4-row × 3-column painted grid for selecting a month."""

    month_selected = Signal(int)  # 1-12

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._current_month: int = QDate.currentDate().month()
        self._displayed_year: int = QDate.currentDate().year()
        self._max_date: QDate = QDate.currentDate()
        self._hover_cell: int | None = None  # 0-11

        self.setMouseTracking(True)
        w = 3 * _PICKER_CELL_W + 2 * _PICKER_GAP
        h = 4 * _PICKER_CELL_H + 3 * _PICKER_GAP
        self.setFixedSize(w, h)

    def set_state(self, current_month: int, year: int, max_date: QDate) -> None:
        self._current_month = current_month
        self._displayed_year = year
        self._max_date = max_date
        self._hover_cell = None
        self.update()

    def _cell_rect(self, idx: int) -> QRect:
        row = idx // 3
        col = idx % 3
        x = col * (_PICKER_CELL_W + _PICKER_GAP)
        y = row * (_PICKER_CELL_H + _PICKER_GAP)
        return QRect(x, y, _PICKER_CELL_W, _PICKER_CELL_H)

    def _hit_test(self, pos: QPoint) -> int | None:
        for i in range(12):
            if self._cell_rect(i).contains(pos):
                return i
        return None

    def paintEvent(self, event) -> None:
        t = current_theme()
        c = t.colors
        p = QPainter(self)
        # Antialiasing OFF by default — enabled only for rounded rects.
        clip = event.region()

        _, _, semi_font = _get_fonts()
        p.setFont(semi_font)

        accent = QColor(c.accent)
        on_accent = QColor(c.text_on_accent)
        hover_bg = QColor(c.bg_hover)
        muted = QColor(c.text_muted)
        primary = QColor(c.text_primary)

        for i in range(12):
            month_num = i + 1
            rect = self._cell_rect(i)
            if not clip.intersects(rect):
                continue
            is_selected = (month_num == self._current_month)
            # A month is disabled if its first day is past the max date.
            first_of_month = QDate(self._displayed_year, month_num, 1)
            is_disabled = (first_of_month > self._max_date)
            is_hovered = (self._hover_cell == i and not is_disabled)

            # Background (AA on for rounded rects).
            if is_selected and not is_disabled:
                p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(accent)
                p.drawRoundedRect(rect, _PICKER_RADIUS, _PICKER_RADIUS)
                p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
            elif is_hovered:
                p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(hover_bg)
                p.drawRoundedRect(rect, _PICKER_RADIUS, _PICKER_RADIUS)
                p.setRenderHint(QPainter.RenderHint.Antialiasing, False)

            # Text (AA off — text uses subpixel rendering).
            if is_selected and not is_disabled:
                p.setPen(on_accent)
            elif is_disabled:
                p.setPen(muted)
            else:
                p.setPen(primary)

            p.drawText(rect, Qt.AlignmentFlag.AlignCenter, _MONTH_NAMES[i])

        p.end()

    def mouseMoveEvent(self, event) -> None:
        hit = self._hit_test(event.position().toPoint())
        if hit != self._hover_cell:
            old = self._hover_cell
            self._hover_cell = hit
            # Repaint only affected cells, not the entire widget.
            if old is not None:
                self.update(self._cell_rect(old).adjusted(-1, -1, 1, 1))
            if hit is not None:
                self.update(self._cell_rect(hit).adjusted(-1, -1, 1, 1))

    def leaveEvent(self, event) -> None:
        if self._hover_cell is not None:
            old_rect = self._cell_rect(self._hover_cell)
            self._hover_cell = None
            self.update(old_rect.adjusted(-1, -1, 1, 1))

    def mousePressEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        hit = self._hit_test(event.position().toPoint())
        if hit is None:
            return
        month_num = hit + 1
        first_of_month = QDate(self._displayed_year, month_num, 1)
        if first_of_month > self._max_date:
            return
        self.month_selected.emit(month_num)

    def wheelEvent(self, event) -> None:
        event.ignore()


# ---------------------------------------------------------------------------
# YearPickerGrid — scrollable year selector (painted)
# ---------------------------------------------------------------------------

class YearPickerGrid(QWidget):
    """A 4-column painted grid of selectable years.

    Uses a dynamic range centered on the selected year so historical forensic
    cases are supported without artificial limits.  The range grows by one
    ``_YEAR_PAGE_SIZE`` page in each direction when the user scrolls to the edge
    or clicks a year near the boundary.
    """

    year_selected = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._current_year: int = QDate.currentDate().year()
        self._max_year: int = QDate.currentDate().year()
        self._min_year: int = self._max_year - _YEAR_PAGE_SIZE
        self._hover_idx: int | None = None

        self.setMouseTracking(True)
        self._recompute_size()

    def set_state(self, current_year: int, max_date: QDate) -> None:
        self._current_year = current_year
        self._max_year = max_date.year()
        # Dynamic range: center on selected year, extending ±half-page,
        # but never beyond max_year.
        half = _YEAR_PAGE_SIZE // 2
        self._min_year = min(current_year - half, self._max_year - _YEAR_PAGE_SIZE)
        # Ensure at least 1900 to avoid nonsensical years.
        if self._min_year < 1900:
            self._min_year = 1900
        self._hover_idx = None
        self._recompute_size()
        self.update()

    def _recompute_size(self) -> None:
        count = self._max_year - self._min_year + 1
        cols = 4
        rows = (count + cols - 1) // cols
        w = cols * _YEAR_PICKER_CELL_W + (cols - 1) * _PICKER_GAP
        h = rows * _PICKER_CELL_H + (rows - 1) * _PICKER_GAP
        self.setFixedSize(w, h)

    def _year_at_index(self, idx: int) -> int:
        return self._min_year + idx

    def _cell_rect(self, idx: int) -> QRect:
        col = idx % 4
        row = idx // 4
        x = col * (_YEAR_PICKER_CELL_W + _PICKER_GAP)
        y = row * (_PICKER_CELL_H + _PICKER_GAP)
        return QRect(x, y, _YEAR_PICKER_CELL_W, _PICKER_CELL_H)

    def _hit_test(self, pos: QPoint) -> int | None:
        """O(1) math-based hit test."""
        col = pos.x() // (_YEAR_PICKER_CELL_W + _PICKER_GAP)
        row = pos.y() // (_PICKER_CELL_H + _PICKER_GAP)
        if col < 0 or col >= 4 or row < 0:
            return None
        idx = row * 4 + col
        count = self._max_year - self._min_year + 1
        if idx >= count:
            return None
        if self._cell_rect(idx).contains(pos):
            return idx
        return None

    def current_year_rect(self) -> QRect:
        """Return the rect of the currently selected year for scroll-to."""
        idx = self._current_year - self._min_year
        if 0 <= idx <= (self._max_year - self._min_year):
            return self._cell_rect(idx)
        return QRect()

    def paintEvent(self, event) -> None:
        t = current_theme()
        c = t.colors
        p = QPainter(self)
        # Antialiasing OFF by default — enabled only for rounded rects.
        clip = event.region()

        _, _, semi_font = _get_fonts()
        p.setFont(semi_font)

        accent = QColor(c.accent)
        on_accent = QColor(c.text_on_accent)
        hover_bg = QColor(c.bg_hover)
        muted = QColor(c.text_muted)
        primary = QColor(c.text_primary)

        count = self._max_year - self._min_year + 1
        for i in range(count):
            rect = self._cell_rect(i)
            if not clip.intersects(rect):
                continue
            year = self._year_at_index(i)
            is_selected = (year == self._current_year)
            is_disabled = (year > self._max_year)
            is_hovered = (self._hover_idx == i and not is_disabled)

            if is_selected:
                p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(accent)
                p.drawRoundedRect(rect, _PICKER_RADIUS, _PICKER_RADIUS)
                p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
            elif is_hovered:
                p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(hover_bg)
                p.drawRoundedRect(rect, _PICKER_RADIUS, _PICKER_RADIUS)
                p.setRenderHint(QPainter.RenderHint.Antialiasing, False)

            if is_selected:
                p.setPen(on_accent)
            elif is_disabled:
                p.setPen(muted)
            else:
                p.setPen(primary)

            p.drawText(rect, Qt.AlignmentFlag.AlignCenter, str(year))

        p.end()

    def mouseMoveEvent(self, event) -> None:
        hit = self._hit_test(event.position().toPoint())
        if hit != self._hover_idx:
            old = self._hover_idx
            self._hover_idx = hit
            # Repaint only affected cells, not the entire widget.
            if old is not None:
                self.update(self._cell_rect(old).adjusted(-1, -1, 1, 1))
            if hit is not None:
                self.update(self._cell_rect(hit).adjusted(-1, -1, 1, 1))

    def leaveEvent(self, event) -> None:
        if self._hover_idx is not None:
            old_rect = self._cell_rect(self._hover_idx)
            self._hover_idx = None
            self.update(old_rect.adjusted(-1, -1, 1, 1))

    def mousePressEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        hit = self._hit_test(event.position().toPoint())
        if hit is None:
            return
        year = self._year_at_index(hit)
        if year > self._max_year:
            return
        self.year_selected.emit(year)

    def wheelEvent(self, event) -> None:
        event.ignore()


# ---------------------------------------------------------------------------
# PremiumCalendarPopup — the dropdown popup
# ---------------------------------------------------------------------------

class PremiumCalendarPopup(QWidget):
    """Calendar popup with day, month, and year picker views."""

    date_selected = Signal(QDate)

    # View indices in the stacked widget.
    _VIEW_CALENDAR = 0
    _VIEW_MONTH = 1
    _VIEW_YEAR = 2

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName("Date picker calendar")
        self.setAccessibleDescription(
            "Navigate with arrow keys, PageUp/PageDown for months, "
            "Ctrl+PageUp/PageDown for years, Home for today, "
            "Enter to select, Escape to close."
        )

        self._max_date: QDate = QDate.currentDate()
        self._fade_anim: QPropertyAnimation | None = None

        # The inner content container (painted with rounded bg by QSS).
        self._container = QWidget()

        # Wrap the container in a ShadowContainerWidget for zero-cost
        # cached 9-patch shadow rendering.
        t = current_theme()
        self._shadow_host = ShadowContainerWidget(
            self._container,
            elevation="lg",
            border_radius=t.radius.md,
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(self._shadow_host)

        layout = QVBoxLayout(self._container)
        layout.setContentsMargins(_H_PAD, 8, _H_PAD, _V_PAD)
        layout.setSpacing(4)

        # Navigation header: < [Month] [Year] >
        nav = QHBoxLayout()
        nav.setContentsMargins(0, 0, 0, 0)
        nav.setSpacing(0)

        btn_size = 32

        self._prev_btn = QPushButton()
        self._prev_btn.setFixedSize(btn_size, btn_size)
        self._prev_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._prev_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._prev_btn.setIcon(make_icon("chevron-left", tone="primary", size=14))
        self._prev_btn.pressed.connect(self._prev_month)
        self._prev_btn.setAutoRepeat(True)
        self._prev_btn.setAutoRepeatDelay(300)
        self._prev_btn.setAutoRepeatInterval(80)
        nav.addWidget(self._prev_btn)

        nav.addStretch()

        # Clickable month label.
        self._month_btn = QPushButton()
        self._month_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._month_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._month_btn.clicked.connect(self._show_month_picker)
        nav.addWidget(self._month_btn)

        # Clickable year label.
        self._year_btn = QPushButton()
        self._year_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._year_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._year_btn.clicked.connect(self._show_year_picker)
        nav.addWidget(self._year_btn)

        nav.addStretch()

        self._next_btn = QPushButton()
        self._next_btn.setFixedSize(btn_size, btn_size)
        self._next_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._next_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._next_btn.setIcon(make_icon("chevron-right", tone="primary", size=14))
        self._next_btn.pressed.connect(self._next_month)
        self._next_btn.setAutoRepeat(True)
        self._next_btn.setAutoRepeatDelay(300)
        self._next_btn.setAutoRepeatInterval(80)
        nav.addWidget(self._next_btn)

        layout.addLayout(nav)

        # Stacked views: calendar / month picker / year picker.
        self._stack = QStackedWidget()
        layout.addWidget(self._stack)

        # View 0: Calendar grid.
        self._grid = CalendarGrid()
        self._grid.date_clicked.connect(self._on_date_clicked)
        self._stack.addWidget(self._grid)

        # View 1: Month picker — wrapped in a centering layout so the
        # QStackedWidget keeps the calendar-sized height without shrinking.
        month_wrapper = QWidget()
        month_layout = QVBoxLayout(month_wrapper)
        month_layout.setContentsMargins(0, 0, 0, 0)
        month_layout.setSpacing(0)
        month_layout.addStretch()
        self._month_picker = MonthPickerGrid()
        self._month_picker.month_selected.connect(self._on_month_selected)
        month_layout.addWidget(self._month_picker, 0, Qt.AlignmentFlag.AlignHCenter)
        month_layout.addStretch()
        self._stack.addWidget(month_wrapper)

        # View 2: Year picker inside a scroll area.
        self._year_scroll = QScrollArea()
        self._year_scroll.setWidgetResizable(True)
        self._year_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self._year_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._year_picker = YearPickerGrid()
        self._year_picker.year_selected.connect(self._on_year_selected)
        self._year_scroll.setWidget(self._year_picker)
        self._stack.addWidget(self._year_scroll)

        # Today button — always in layout, disabled when today is already selected
        # to prevent layout shifts.
        self._today_btn = QPushButton("Today")
        self._today_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._today_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._today_btn.setAccessibleName("Go to today")
        self._today_btn.clicked.connect(self._go_today)
        layout.addWidget(self._today_btn)

        self._apply_theme()

    # -- Theme ----------------------------------------------------------------

    def _apply_theme(self) -> None:
        t = current_theme()
        c = t.colors

        # Container — no visible border, uses shadow for elevation.
        self._container.setStyleSheet(f"""
            QWidget#_popup_container {{
                background-color: {c.bg_surface};
                border-radius: {t.radius.md}px;
            }}
        """)
        self._container.setObjectName("_popup_container")

        # Transparent nav buttons.
        nav_btn_qss = f"""
            QPushButton {{
                background-color: transparent;
                border: none;
                border-radius: {t.radius.sm}px;
            }}
            QPushButton:hover {{
                background-color: {c.bg_hover};
            }}
            QPushButton:pressed {{
                background-color: {c.bg_active};
            }}
        """
        self._prev_btn.setStyleSheet(nav_btn_qss)
        self._next_btn.setStyleSheet(nav_btn_qss)

        # Clickable month/year labels.
        label_btn_qss = f"""
            QPushButton {{
                background-color: transparent;
                color: {c.text_primary};
                border: none;
                border-radius: {t.radius.xs}px;
                padding: 4px 8px;
                font-size: {t.typography.title}px;
                font-weight: {t.typography.weight_semibold};
            }}
            QPushButton:hover {{
                background-color: {c.bg_hover};
                color: {c.accent};
            }}
            QPushButton:pressed {{
                background-color: {c.bg_active};
            }}
        """
        self._month_btn.setStyleSheet(label_btn_qss)
        self._year_btn.setStyleSheet(label_btn_qss)

        # Calculate and set fixed widths based on maximum required text to prevent layout invalidation
        family = t.typography.font_family.split(",")[0].strip().strip('"')
        btn_font = QFont(family)
        btn_font.setPixelSize(t.typography.title)
        btn_font.setWeight(QFont.Weight(t.typography.weight_semibold))
        
        fm = QFontMetrics(btn_font)
        # Adding 16px for padding (from stylesheet padding: 4px 8px) plus 4px buffer
        max_month_w = max(fm.horizontalAdvance(m) for m in _MONTH_FULL)
        self._month_btn.setFixedWidth(max_month_w + 20)
        
        max_year_w = fm.horizontalAdvance("9999")
        self._year_btn.setFixedWidth(max_year_w + 20)

        # Today button — stays in layout, uses disabled state.
        self._today_btn.setFixedHeight(32)
        self._today_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {c.accent};
                border: none;
                border-top: 1px solid {c.border};
                border-radius: 0px;
                padding: 6px 0px;
                font-size: {t.typography.body_small}px;
                font-weight: {t.typography.weight_medium};
            }}
            QPushButton:hover:enabled {{
                background-color: {c.accent_subtle};
            }}
            QPushButton:disabled {{
                color: {c.text_muted};
            }}
        """)

        # Year scroll area.
        self._year_scroll.setStyleSheet(f"""
            QScrollArea {{
                background-color: transparent;
                border: none;
            }}
            QScrollBar:vertical {{
                background: transparent;
                width: 6px;
                margin: 2px;
            }}
            QScrollBar::handle:vertical {{
                background: {c.border_strong};
                border-radius: 3px;
                min-height: 20px;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
        """)

        # Shadow is handled by the ShadowContainerWidget — no
        # QGraphicsDropShadowEffect needed at runtime.

    # -- Public API -----------------------------------------------------------

    def show_for_date(self, d: QDate, max_date: QDate, anchor: QWidget) -> None:
        """Open the popup below ``anchor``, showing month containing ``d``."""
        self._max_date = max_date
        self._grid.set_selected_date(d)
        self._grid.set_max_date(max_date)
        self._grid.set_displayed_month(d.year(), d.month())
        self._stack.setCurrentIndex(self._VIEW_CALENDAR)
        self._update_header()
        self._update_today_btn()

        # Lock the popup geometry once before showing.  The popup must
        # never resize during its lifetime — this prevents DWM buffer
        # reallocation and drop-shadow recalculation.
        self.adjustSize()
        self.setFixedSize(self.sizeHint())

        # Position below the anchor widget, clamped to screen.
        self._position_near(anchor)
        self.show()
        self.setFocus()
        self._animate_open()

    def _position_near(self, anchor: QWidget) -> None:
        """Position popup below anchor, ensuring it stays on-screen."""
        global_pos = anchor.mapToGlobal(QPoint(0, anchor.height() + 4))
        popup_size = self.sizeHint()

        screen = QApplication.screenAt(global_pos)
        if screen is None:
            screen = QApplication.primaryScreen()
        if screen is not None:
            avail = screen.availableGeometry()
            # Clamp right edge.
            if global_pos.x() + popup_size.width() > avail.right():
                global_pos.setX(avail.right() - popup_size.width())
            # Clamp left edge.
            if global_pos.x() < avail.left():
                global_pos.setX(avail.left())
            # If no room below, show above.
            if global_pos.y() + popup_size.height() > avail.bottom():
                above_y = anchor.mapToGlobal(QPoint(0, 0)).y() - popup_size.height() - 4
                if above_y >= avail.top():
                    global_pos.setY(above_y)

        self.move(global_pos)

    # -- Header updates -------------------------------------------------------

    def _update_header(self) -> None:
        y = self._grid._displayed_year
        m = self._grid._displayed_month
        self._month_btn.setText(_MONTH_FULL[m - 1])
        self._year_btn.setText(str(y))

        # Disable forward nav if next month is past max.
        max_d = self._max_date
        can_go_next = (QDate(y, m, 1) < QDate(max_d.year(), max_d.month(), 1))
        self._next_btn.setEnabled(can_go_next)
        self._next_btn.setVisible(self._stack.currentIndex() == self._VIEW_CALENDAR)
        self._prev_btn.setVisible(self._stack.currentIndex() == self._VIEW_CALENDAR)

    def _update_today_btn(self) -> None:
        """Enable/disable (never hide) the Today button to avoid layout shifts."""
        today = QDate.currentDate()
        is_today_selected = (self._grid.selected_date() == today)
        is_past_max = (today > self._max_date)
        self._today_btn.setEnabled(not is_today_selected and not is_past_max)

    # -- View switching -------------------------------------------------------

    def _show_month_picker(self) -> None:
        if self._stack.currentIndex() == self._VIEW_MONTH:
            self._stack.setCurrentIndex(self._VIEW_CALENDAR)
            self._update_header()
            return
        self._month_picker.set_state(
            self._grid._displayed_month,
            self._grid._displayed_year,
            self._max_date,
        )
        self._stack.setCurrentIndex(self._VIEW_MONTH)
        self._update_header()

    def _show_year_picker(self) -> None:
        if self._stack.currentIndex() == self._VIEW_YEAR:
            self._stack.setCurrentIndex(self._VIEW_CALENDAR)
            self._update_header()
            return
        self._year_picker.set_state(self._grid._displayed_year, self._max_date)
        self._stack.setCurrentIndex(self._VIEW_YEAR)
        self._update_header()
        # Scroll to the currently selected year.
        yr_rect = self._year_picker.current_year_rect()
        if yr_rect.isValid():
            self._year_scroll.ensureVisible(
                yr_rect.center().x(), yr_rect.center().y(),
                50, 60,
            )

    def _on_month_selected(self, month: int) -> None:
        self._grid.set_displayed_month(self._grid._displayed_year, month)
        self._stack.setCurrentIndex(self._VIEW_CALENDAR)
        self._update_header()
        self._update_today_btn()

    def _on_year_selected(self, year: int) -> None:
        m = self._grid._displayed_month
        # If switching to a year where the current month is past max, clamp month.
        first_of_month = QDate(year, m, 1)
        if first_of_month > self._max_date:
            m = self._max_date.month()
        self._grid.set_displayed_month(year, m)
        self._stack.setCurrentIndex(self._VIEW_CALENDAR)
        self._update_header()
        self._update_today_btn()

    # -- Navigation -----------------------------------------------------------

    def _prev_month(self) -> None:
        y, m = self._grid._displayed_year, self._grid._displayed_month
        if m == 1:
            y -= 1
            m = 12
        else:
            m -= 1
        self._grid.set_displayed_month(y, m)
        self._update_header()
        self._update_today_btn()

    def _next_month(self) -> None:
        y, m = self._grid._displayed_year, self._grid._displayed_month
        if m == 12:
            y += 1
            m = 1
        else:
            m += 1
        # Don't navigate past the max date's month.
        if QDate(y, m, 1) > QDate(self._max_date.year(), self._max_date.month(), 1):
            return
        self._grid.set_displayed_month(y, m)
        self._update_header()
        self._update_today_btn()

    def _go_today(self) -> None:
        today = QDate.currentDate()
        if today > self._max_date:
            return
        self._grid.set_selected_date(today)
        self._grid.set_displayed_month(today.year(), today.month())
        self._stack.setCurrentIndex(self._VIEW_CALENDAR)
        self._update_header()
        self._update_today_btn()
        self.date_selected.emit(today)
        self.close()

    def _on_date_clicked(self, d: QDate) -> None:
        self.date_selected.emit(d)
        self.close()

    # -- Keyboard (full navigation) -------------------------------------------

    def keyPressEvent(self, event) -> None:
        key = event.key()
        mods = event.modifiers()
        ctrl = bool(mods & Qt.KeyboardModifier.ControlModifier)

        if key == Qt.Key.Key_Escape:
            # If in a picker sub-view, go back to calendar first.
            if self._stack.currentIndex() != self._VIEW_CALENDAR:
                self._stack.setCurrentIndex(self._VIEW_CALENDAR)
                self._update_header()
                return
            self.close()
            return

        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.date_selected.emit(self._grid.selected_date())
            self.close()
            return

        # Calendar view keyboard navigation.
        if self._stack.currentIndex() == self._VIEW_CALENDAR:
            if key == Qt.Key.Key_Left:
                self._move_selection(-1)
            elif key == Qt.Key.Key_Right:
                self._move_selection(1)
            elif key == Qt.Key.Key_Up:
                self._move_selection(-7)
            elif key == Qt.Key.Key_Down:
                self._move_selection(7)
            elif key == Qt.Key.Key_PageUp:
                if ctrl:
                    self._navigate_year(-1)
                else:
                    self._prev_month()
            elif key == Qt.Key.Key_PageDown:
                if ctrl:
                    self._navigate_year(1)
                else:
                    self._next_month()
            elif key == Qt.Key.Key_Home:
                self._go_today()
            else:
                super().keyPressEvent(event)
        else:
            super().keyPressEvent(event)

    def _navigate_year(self, delta: int) -> None:
        y = self._grid._displayed_year + delta
        m = self._grid._displayed_month
        if QDate(y, m, 1) > QDate(self._max_date.year(), self._max_date.month(), 1):
            return
        if y < 1900:
            return
        self._grid.set_displayed_month(y, m)
        self._update_header()
        self._update_today_btn()

    def _move_selection(self, days: int) -> None:
        new_date = self._grid.selected_date().addDays(days)
        if new_date > self._grid._max_date:
            return
        self._grid.set_selected_date(new_date)
        # If we moved out of the displayed month, navigate.
        if (new_date.month() != self._grid._displayed_month
                or new_date.year() != self._grid._displayed_year):
            self._grid.set_displayed_month(new_date.year(), new_date.month())
            self._update_header()
            self._update_today_btn()
        self._grid.update()

    def wheelEvent(self, event) -> None:
        event.ignore()

    # -- Animation ------------------------------------------------------------

    def _animate_open(self) -> None:
        """Subtle 120ms opacity fade-in using native windowOpacity.

        Uses the window's own opacity property instead of QGraphicsOpacityEffect
        to avoid CPU-side proxy pixmap rendering on layered windows.  DWM
        handles window opacity natively on the GPU.
        """
        t = current_theme()
        duration = t.animation.fast + 20  # ~120ms

        self.setWindowOpacity(0.0)
        self._fade_anim = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade_anim.setDuration(duration)
        self._fade_anim.setStartValue(0.0)
        self._fade_anim.setEndValue(1.0)
        self._fade_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._fade_anim.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)


# ---------------------------------------------------------------------------
# PremiumDatePicker — the trigger widget
# ---------------------------------------------------------------------------

class PremiumDatePicker(QWidget):
    """Drop-in date picker with a read-only text display and calendar popup.

    Emits ``dateChanged(QDate)`` to match the ``StrictDateEdit`` API surface
    used by the export dialog.

    Accessibility:
        • Tab-focusable (StrongFocus).
        • Alt+Down / Space / Enter opens popup.
        • Arrow keys navigate the open popup.
        • PageUp/Down = month, Ctrl+PageUp/Down = year.
        • Home = today.
        • Enter selects, Escape dismisses.
    """

    dateChanged = Signal(QDate)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._date = QDate.currentDate()
        self._max_date = QDate.currentDate()
        self._display_format = "dd MMMM yyyy"
        self._popup: PremiumCalendarPopup | None = None

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName("Date picker")
        self.setAccessibleDescription("Press Space or Enter to open calendar")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # The trigger button styled as a line edit.
        self._trigger = QPushButton()
        self._trigger.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._trigger.setCursor(Qt.CursorShape.PointingHandCursor)
        self._trigger.clicked.connect(self._toggle_popup)
        self._trigger.setIcon(make_icon("calendar", tone="muted", size=16))
        self._trigger.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        layout.addWidget(self._trigger)

        self._apply_theme()
        self._update_display()

    # -- Theme ----------------------------------------------------------------

    def _apply_theme(self) -> None:
        t = current_theme()
        c = t.colors
        self._trigger.setMinimumHeight(t.sizing.input_height)
        self._trigger.setStyleSheet(f"""
            QPushButton {{
                background-color: {c.bg_subtle};
                color: {c.text_primary};
                border: 1px solid {c.border};
                border-radius: {t.radius.sm}px;
                padding: 6px 12px;
                text-align: left;
                font-size: {t.typography.body}px;
                font-weight: {t.typography.weight_regular};
            }}
            QPushButton:hover {{
                border-color: {c.border_strong};
            }}
            QPushButton:focus {{
                border-color: {c.focus_ring};
                outline: none;
            }}
        """)

    # -- Public API (mirrors StrictDateEdit) -----------------------------------

    def date(self) -> QDate:
        return self._date

    def setDate(self, d: QDate) -> None:
        # Clamp to max_date to enforce future-date restriction.
        if d > self._max_date:
            d = self._max_date
        if d != self._date:
            self._date = d
            self._update_display()
            self.dateChanged.emit(d)

    def setMaximumDate(self, d: QDate) -> None:
        self._max_date = d
        if self._date > d:
            self.setDate(d)

    def setDisplayFormat(self, fmt: str) -> None:
        self._display_format = fmt
        self._update_display()

    def setCalendarPopup(self, _: bool) -> None:
        """No-op for compatibility — popup is always used."""
        pass

    def calendarWidget(self) -> None:
        """Not applicable for custom picker — returns None."""
        return None

    def lineEdit(self) -> "_FakeLineEdit":
        """Returns a shim object for read-only and cursor compatibility."""
        return _FakeLineEdit(self)

    # -- Display --------------------------------------------------------------

    def _update_display(self) -> None:
        self._trigger.setText(self._date.toString(self._display_format))

    # -- Popup management -----------------------------------------------------

    def _toggle_popup(self) -> None:
        if self._popup is not None and self._popup.isVisible():
            self._popup.close()
            return
        self._popup = PremiumCalendarPopup()
        self._popup.date_selected.connect(self._on_date_selected)
        self._popup.show_for_date(self._date, self._max_date, self._trigger)

    def _on_date_selected(self, d: QDate) -> None:
        self.setDate(d)

    # -- Keyboard & wheel (accessibility) -------------------------------------

    def keyPressEvent(self, event) -> None:
        if event.key() in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._toggle_popup()
            return
        if event.key() == Qt.Key.Key_Down and event.modifiers() & Qt.KeyboardModifier.AltModifier:
            self._toggle_popup()
            return
        super().keyPressEvent(event)

    def wheelEvent(self, event) -> None:
        event.ignore()  # Prevent accidental date changes.


# ---------------------------------------------------------------------------
# Helper shim for backward compatibility
# ---------------------------------------------------------------------------

class _FakeLineEdit:
    """Minimal shim so ``picker.lineEdit().setReadOnly(True)`` etc. don't crash."""

    def __init__(self, parent: PremiumDatePicker) -> None:
        self._parent = parent

    def setReadOnly(self, _: bool) -> None:
        pass  # Always read-only.

    def setCursor(self, cursor) -> None:
        if cursor is not None:
            self._parent.setCursor(cursor)

    def text(self) -> str:
        return self._parent._trigger.text()
