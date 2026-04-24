"""Unit tests for date utilities."""

from datetime import date

import pytest

from reminders.services import date_utils


class TestNextWorkingDay:
    """Test suite for get_next_working_day function."""

    @pytest.mark.parametrize(
        "input_date,expected",
        [
            (date(2025, 11, 21), date(2025, 11, 24)),  # Friday -> Monday
            (date(2025, 11, 22), date(2025, 11, 24)),  # Saturday -> Monday
            (date(2025, 11, 23), date(2025, 11, 24)),  # Sunday -> Monday
            (date(2025, 11, 20), date(2025, 11, 21)),  # Thursday -> Friday
            (date(2025, 11, 24), date(2025, 11, 25)),  # Monday -> Tuesday
            (date(2025, 11, 25), date(2025, 11, 26)),  # Tuesday -> Wednesday
            (date(2025, 11, 26), date(2025, 11, 27)),  # Wednesday -> Thursday
        ],
    )
    def test_next_working_day(self, input_date, expected):
        """Test next working day calculation for various days of the week."""
        assert date_utils.get_next_working_day(input_date) == expected


class TestNextWeekday:
    """Test suite for get_next_weekday function."""

    def test_get_next_monday_from_thursday(self):
        """Test getting next Monday from Thursday."""
        input_date = date(2025, 11, 20)  # Thursday
        expected = date(2025, 11, 24)  # Next Monday
        assert date_utils.get_next_weekday(input_date, 0) == expected

    def test_get_next_monday_from_monday(self):
        """Test getting next Monday from Monday (should be next week)."""
        input_date = date(2025, 11, 24)  # Monday
        expected = date(2025, 12, 1)  # Next Monday
        assert date_utils.get_next_weekday(input_date, 0) == expected

    def test_get_next_friday_from_wednesday(self):
        """Test getting next Friday from Wednesday."""
        input_date = date(2025, 11, 19)  # Wednesday
        expected = date(2025, 11, 21)  # This Friday
        assert date_utils.get_next_weekday(input_date, 4) == expected

    def test_get_next_wednesday_from_friday(self):
        """Test getting next Wednesday from Friday."""
        input_date = date(2025, 11, 21)  # Friday
        expected = date(2025, 11, 26)  # Next Wednesday
        assert date_utils.get_next_weekday(input_date, 2) == expected


class TestEarlyNextWeek:
    """Test suite for get_early_next_week function."""

    @pytest.mark.parametrize(
        "input_date,expected",
        [
            (date(2025, 11, 20), date(2025, 11, 24)),  # Thursday -> Monday
            (date(2025, 11, 21), date(2025, 11, 24)),  # Friday -> Monday
            (date(2025, 11, 22), date(2025, 11, 24)),  # Saturday -> Monday
            (date(2025, 11, 23), date(2025, 11, 24)),  # Sunday -> Monday
            (date(2025, 11, 24), date(2025, 12, 1)),  # Monday -> Next Monday
        ],
    )
    def test_early_next_week(self, input_date, expected):
        """Test getting early next week (Monday) from various days."""
        assert date_utils.get_early_next_week(input_date) == expected


class TestMidNextWeek:
    """Test suite for get_mid_next_week function."""

    @pytest.mark.parametrize(
        "input_date,expected",
        [
            (date(2025, 11, 20), date(2025, 11, 26)),  # Thursday -> Wednesday
            (date(2025, 11, 24), date(2025, 11, 26)),  # Monday -> Wednesday
            (date(2025, 11, 26), date(2025, 12, 3)),  # Wednesday -> Next Wednesday
        ],
    )
    def test_mid_next_week(self, input_date, expected):
        """Test getting mid next week (Wednesday) from various days."""
        assert date_utils.get_mid_next_week(input_date) == expected


class TestEndOfNextWeek:
    """Test suite for get_end_of_next_week function."""

    @pytest.mark.parametrize(
        "input_date,expected",
        [
            (date(2025, 11, 20), date(2025, 11, 21)),  # Thursday -> Friday
            (date(2025, 11, 21), date(2025, 11, 28)),  # Friday -> Next Friday
            (date(2025, 11, 24), date(2025, 11, 28)),  # Monday -> Friday
            (date(2025, 11, 22), date(2025, 11, 28)),  # Saturday -> Next Friday
        ],
    )
    def test_end_of_next_week(self, input_date, expected):
        """Test getting end of next week (Friday) from various days."""
        assert date_utils.get_end_of_next_week(input_date) == expected


class TestMonthBoundaries:
    """Test date calculations across month boundaries."""

    def test_next_working_day_across_month(self):
        """Test next working day calculation across month boundary."""
        input_date = date(2025, 11, 30)  # Sunday, end of November
        expected = date(2025, 12, 1)  # Monday, start of December
        assert date_utils.get_next_working_day(input_date) == expected

    def test_early_next_week_across_year(self):
        """Test early next week calculation across year boundary."""
        input_date = date(2025, 12, 30)  # Tuesday
        expected = date(2026, 1, 5)  # Next Monday
        assert date_utils.get_early_next_week(input_date) == expected
