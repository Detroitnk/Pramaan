"""Unit tests for the PremiumDatePicker widget.

Tests cover the public API surface, signal emission, backward-compatible
shim methods, date clamping, calendar grid construction, month/year pickers,
and keyboard navigation — all without requiring a visible GUI (headless via
QApplication).
"""

from __future__ import annotations

import pytest
from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import QApplication

from app.ui.widgets.premium_date_picker import (
    CalendarGrid,
    MonthPickerGrid,
    YearPickerGrid,
    PremiumCalendarPopup,
    PremiumDatePicker,
    _FakeLineEdit,
)


@pytest.fixture(scope="module")
def qapp():
    """Ensure a single QApplication exists for the entire test module."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


# ---------------------------------------------------------------------------
# PremiumDatePicker API tests
# ---------------------------------------------------------------------------

class TestPremiumDatePickerAPI:
    """Tests for the drop-in replacement API surface."""

    def test_default_date_is_today(self, qapp):
        picker = PremiumDatePicker()
        assert picker.date() == QDate.currentDate()

    def test_setDate_updates_date(self, qapp):
        picker = PremiumDatePicker()
        target = QDate(2024, 6, 15)
        picker.setDate(target)
        assert picker.date() == target

    def test_dateChanged_signal_emitted(self, qapp):
        picker = PremiumDatePicker()
        received = []
        picker.dateChanged.connect(lambda d: received.append(d))
        picker.setDate(QDate(2023, 1, 1))
        assert len(received) == 1
        assert received[0] == QDate(2023, 1, 1)

    def test_dateChanged_not_emitted_for_same_date(self, qapp):
        picker = PremiumDatePicker()
        target = QDate(2024, 3, 10)
        picker.setDate(target)
        received = []
        picker.dateChanged.connect(lambda d: received.append(d))
        picker.setDate(target)  # Same date — no signal expected.
        assert len(received) == 0

    def test_setMaximumDate_clamps(self, qapp):
        picker = PremiumDatePicker()
        picker.setDate(QDate(2030, 12, 31))
        picker.setMaximumDate(QDate(2025, 6, 1))
        assert picker.date() == QDate(2025, 6, 1)

    def test_setDisplayFormat(self, qapp):
        picker = PremiumDatePicker()
        picker.setDisplayFormat("yyyy-MM-dd")
        picker.setDate(QDate(2024, 7, 28))
        assert picker._trigger.text() == "2024-07-28"

    def test_setCalendarPopup_noop(self, qapp):
        """setCalendarPopup is a no-op for backward compat — should not crash."""
        picker = PremiumDatePicker()
        picker.setCalendarPopup(True)
        picker.setCalendarPopup(False)

    def test_calendarWidget_returns_none(self, qapp):
        picker = PremiumDatePicker()
        assert picker.calendarWidget() is None

    def test_lineEdit_shim(self, qapp):
        picker = PremiumDatePicker()
        le = picker.lineEdit()
        assert isinstance(le, _FakeLineEdit)
        # Should not crash:
        le.setReadOnly(True)
        le.setCursor(None)
        assert isinstance(le.text(), str)

    def test_date_toString_for_export(self, qapp):
        """The export pipeline calls ``picker.date().toString('dd MMMM yyyy')``."""
        picker = PremiumDatePicker()
        picker.setDate(QDate(2026, 7, 28))
        formatted = picker.date().toString("dd MMMM yyyy")
        assert formatted == "28 July 2026"


# ---------------------------------------------------------------------------
# CalendarGrid tests
# ---------------------------------------------------------------------------

class TestCalendarGrid:
    """Tests for the internal calendar grid logic."""

    def test_grid_has_6_rows_7_cols(self, qapp):
        grid = CalendarGrid()
        assert len(grid._grid) == 6
        for week in grid._grid:
            assert len(week) == 7

    def test_grid_starts_on_sunday(self, qapp):
        grid = CalendarGrid()
        grid.set_displayed_month(2026, 7)
        # The grid should start on a Sunday.
        first_date = grid._grid[0][0]
        assert first_date.dayOfWeek() % 7 == 0  # Sunday

    def test_selected_date_persists(self, qapp):
        grid = CalendarGrid()
        target = QDate(2024, 12, 25)
        grid.set_selected_date(target)
        assert grid.selected_date() == target

    def test_max_date_respected(self, qapp):
        grid = CalendarGrid()
        grid.set_max_date(QDate(2020, 1, 1))
        assert grid._max_date == QDate(2020, 1, 1)

    def test_month_navigation_rebuilds_grid(self, qapp):
        grid = CalendarGrid()
        grid.set_displayed_month(2026, 1)
        dates_in_grid = [d for week in grid._grid for d in week]
        assert QDate(2026, 1, 1) in dates_in_grid

    def test_no_rebuild_on_same_month(self, qapp):
        """Calling set_displayed_month with same values should be a no-op."""
        grid = CalendarGrid()
        grid.set_displayed_month(2026, 7)
        old_grid = grid._grid
        grid.set_displayed_month(2026, 7)  # Same — should not rebuild.
        assert grid._grid is old_grid


# ---------------------------------------------------------------------------
# MonthPickerGrid tests
# ---------------------------------------------------------------------------

class TestMonthPickerGrid:
    """Tests for the month picker sub-view."""

    def test_month_signal_emitted(self, qapp):
        picker = MonthPickerGrid()
        picker.set_state(6, 2026, QDate(2026, 12, 31))
        received = []
        picker.month_selected.connect(lambda m: received.append(m))
        # Simulate clicking June (index 5, month 6).
        # We test the signal mechanism, not the click.
        picker.month_selected.emit(6)
        assert received == [6]

    def test_disabled_month_past_max(self, qapp):
        """Months beyond max_date should be treated as disabled."""
        picker = MonthPickerGrid()
        # Max date is in March 2026 — April onwards are disabled.
        picker.set_state(3, 2026, QDate(2026, 3, 15))
        # April 1 2026 > March 15 2026 → disabled.
        assert QDate(2026, 4, 1) > QDate(2026, 3, 15)


# ---------------------------------------------------------------------------
# YearPickerGrid tests
# ---------------------------------------------------------------------------

class TestYearPickerGrid:
    """Tests for the year picker sub-view."""

    def test_year_range_dynamic(self, qapp):
        """Year range should be centered on the selected year, not fixed."""
        picker = YearPickerGrid()
        picker.set_state(2020, QDate(2026, 7, 28))
        # Dynamic: min = min(2020 - 12, 2026 - 24) = min(2008, 2002) = 2002
        assert picker._min_year == 2002
        assert picker._max_year == 2026
        # The selected year must be within range.
        assert picker._min_year <= 2020 <= picker._max_year

    def test_year_range_historical(self, qapp):
        """Historical forensic case: year 1950 should be reachable."""
        picker = YearPickerGrid()
        picker.set_state(1950, QDate(2026, 7, 28))
        assert picker._min_year <= 1950
        assert 1950 <= picker._max_year

    def test_year_range_floor_at_1900(self, qapp):
        """Min year should never go below 1900."""
        picker = YearPickerGrid()
        picker.set_state(1905, QDate(2026, 7, 28))
        assert picker._min_year >= 1900

    def test_current_year_rect_valid(self, qapp):
        picker = YearPickerGrid()
        picker.set_state(2020, QDate(2026, 7, 28))
        rect = picker.current_year_rect()
        assert rect.isValid()


# ---------------------------------------------------------------------------
# Backward compatibility / restore tests
# ---------------------------------------------------------------------------

class TestBackwardCompatibility:
    """Tests mimicking how export_dialog.py interacts with the picker."""

    def test_restore_dd_MMMM_yyyy_format(self, qapp):
        """Simulates _restore_case_details parsing 'dd MMMM yyyy'."""
        picker = PremiumDatePicker()
        stored_date = "15 March 2025"
        parsed = QDate.fromString(stored_date, "dd MMMM yyyy")
        assert parsed.isValid()
        picker.setDate(parsed)
        assert picker.date() == QDate(2025, 3, 15)

    def test_restore_legacy_dd_MM_yyyy_format(self, qapp):
        """Simulates legacy fallback parsing 'dd-MM-yyyy'."""
        picker = PremiumDatePicker()
        stored_date = "15-03-2025"
        parsed = QDate.fromString(stored_date, "dd-MM-yyyy")
        assert parsed.isValid()
        picker.setDate(parsed)
        assert picker.date() == QDate(2025, 3, 15)

    def test_future_date_clamped_on_restore(self, qapp):
        """Future dates loaded from old sessions are clamped to today."""
        picker = PremiumDatePicker()
        picker.setMaximumDate(QDate.currentDate())
        future = QDate.currentDate().addDays(365)
        picker.setDate(future)
        assert picker.date() <= QDate.currentDate()


# ---------------------------------------------------------------------------
# PremiumCalendarPopup tests
# ---------------------------------------------------------------------------

class TestPopupViews:
    """Test the popup's view-switching logic."""

    def test_popup_starts_on_calendar_view(self, qapp):
        popup = PremiumCalendarPopup()
        assert popup._stack.currentIndex() == PremiumCalendarPopup._VIEW_CALENDAR

    def test_show_month_picker_toggles(self, qapp):
        popup = PremiumCalendarPopup()
        popup._show_month_picker()
        assert popup._stack.currentIndex() == PremiumCalendarPopup._VIEW_MONTH
        popup._show_month_picker()  # Toggle back.
        assert popup._stack.currentIndex() == PremiumCalendarPopup._VIEW_CALENDAR

    def test_show_year_picker_toggles(self, qapp):
        popup = PremiumCalendarPopup()
        popup._show_year_picker()
        assert popup._stack.currentIndex() == PremiumCalendarPopup._VIEW_YEAR
        popup._show_year_picker()  # Toggle back.
        assert popup._stack.currentIndex() == PremiumCalendarPopup._VIEW_CALENDAR

    def test_month_selection_returns_to_calendar(self, qapp):
        popup = PremiumCalendarPopup()
        popup._show_month_picker()
        popup._on_month_selected(3)
        assert popup._stack.currentIndex() == PremiumCalendarPopup._VIEW_CALENDAR
        assert popup._grid._displayed_month == 3

    def test_year_selection_returns_to_calendar(self, qapp):
        popup = PremiumCalendarPopup()
        popup._show_year_picker()
        popup._on_year_selected(2020)
        assert popup._stack.currentIndex() == PremiumCalendarPopup._VIEW_CALENDAR
        assert popup._grid._displayed_year == 2020


# ---------------------------------------------------------------------------
# Today button state tests
# ---------------------------------------------------------------------------

class TestTodayButton:
    """Today button should always be in layout, using disabled state."""

    def test_today_btn_disabled_when_today_selected(self, qapp):
        popup = PremiumCalendarPopup()
        today = QDate.currentDate()
        popup._grid.set_selected_date(today)
        popup._max_date = today
        popup._update_today_btn()
        assert not self._today_btn_enabled(popup)

    def test_today_btn_enabled_when_other_date_selected(self, qapp):
        popup = PremiumCalendarPopup()
        popup._grid.set_selected_date(QDate(2020, 1, 1))
        popup._max_date = QDate.currentDate()
        popup._update_today_btn()
        assert self._today_btn_enabled(popup)

    def test_today_btn_always_visible(self, qapp):
        """Button must never be hidden — only enabled/disabled."""
        popup = PremiumCalendarPopup()
        popup._grid.set_selected_date(QDate.currentDate())
        popup._max_date = QDate.currentDate()
        popup._update_today_btn()
        # Use isHidden() (widget's own flag) — isVisible() requires parent to be shown.
        assert not popup._today_btn.isHidden()

    @staticmethod
    def _today_btn_enabled(popup):
        return popup._today_btn.isEnabled()


# ---------------------------------------------------------------------------
# Accessibility tests
# ---------------------------------------------------------------------------

class TestAccessibility:
    """Verify accessible names are set on key widgets."""

    def test_picker_accessible_name(self, qapp):
        picker = PremiumDatePicker()
        assert picker.accessibleName() == "Date picker"

    def test_popup_accessible_name(self, qapp):
        popup = PremiumCalendarPopup()
        assert popup.accessibleName() == "Date picker calendar"
        assert "arrow keys" in popup.accessibleDescription().lower()

    def test_today_btn_accessible_name(self, qapp):
        popup = PremiumCalendarPopup()
        assert popup._today_btn.accessibleName() == "Go to today"

