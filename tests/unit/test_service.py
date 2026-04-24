"""Unit tests for reminder service."""

from datetime import date, datetime, timedelta
from unittest.mock import Mock
from uuid import uuid4

import pytest

from reminders.config import Settings
from reminders.exceptions import InvalidDateError, ReminderNotFoundError
from reminders.models import Reminder, ReminderPriority, ReminderStatus, SnoozeStrategy
from reminders.services.reminder_service import ReminderService


class TestReminderService:
    """Test suite for ReminderService."""

    @pytest.fixture
    def mock_repository(self):
        """Provide a mock repository."""
        return Mock()

    @pytest.fixture
    def settings(self):
        """Provide test settings."""
        return Settings(default_creation_strategy=SnoozeStrategy.EARLY_NEXT_WEEK)

    @pytest.fixture
    def service(self, mock_repository, settings):
        """Provide a service instance with mocked dependencies."""
        return ReminderService(repository=mock_repository, settings=settings)

    def test_create_reminder_with_due_date(self, service, mock_repository):
        """Test creating a reminder with explicit due date."""
        content = "Test reminder"
        due_date = date(2025, 11, 25)

        # Mock repository response
        expected_reminder = Reminder(
            id=uuid4(),
            content=content,
            due_date=due_date,
            status=ReminderStatus.PENDING,
            created_at=datetime.now(),
        )
        mock_repository.create.return_value = expected_reminder

        result = service.create_reminder(content, due_date)

        assert result == expected_reminder
        mock_repository.create.assert_called_once()
        created_reminder = mock_repository.create.call_args[0][0]
        assert created_reminder.content == content
        assert created_reminder.due_date == due_date
        assert created_reminder.status == ReminderStatus.PENDING

    def test_create_reminder_without_due_date(self, service, mock_repository):
        """Test creating a reminder without due date uses default strategy."""
        content = "Test reminder"

        # Mock repository response
        expected_reminder = Reminder(
            id=uuid4(),
            content=content,
            due_date=date(2025, 11, 24),  # Next Monday from Nov 21
            status=ReminderStatus.PENDING,
            created_at=datetime.now(),
        )
        mock_repository.create.return_value = expected_reminder

        result = service.create_reminder(content)

        assert result == expected_reminder
        mock_repository.create.assert_called_once()
        created_reminder = mock_repository.create.call_args[0][0]
        assert created_reminder.content == content
        assert created_reminder.status == ReminderStatus.PENDING
        # Due date should be calculated based on default strategy

    def test_complete_reminder_existing(self, service, mock_repository):
        """Test completing an existing reminder."""
        reminder_id = uuid4()
        original = Reminder(
            id=reminder_id,
            content="Test",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
        )
        completed = Reminder(
            id=reminder_id,
            content="Test",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.COMPLETED,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
            completed_at=datetime(2025, 11, 25, 14, 30, 0),
        )

        mock_repository.get_by_id.return_value = original
        mock_repository.update.return_value = completed

        result = service.complete_reminder(reminder_id)

        assert result.status == ReminderStatus.COMPLETED
        mock_repository.get_by_id.assert_called_once_with(reminder_id)
        mock_repository.update.assert_called_once()

        # Verify completed_at was set
        updated_reminder = mock_repository.update.call_args[0][0]
        assert updated_reminder.completed_at is not None
        assert updated_reminder.status == ReminderStatus.COMPLETED

    def test_complete_reminder_not_found(self, service, mock_repository):
        """Test completing a non-existent reminder raises error."""
        reminder_id = uuid4()
        mock_repository.get_by_id.return_value = None

        with pytest.raises(ReminderNotFoundError):
            service.complete_reminder(reminder_id)

    def test_snooze_reminder_next_working_day(self, service, mock_repository):
        """Test snoozing reminder to next working day."""
        reminder_id = uuid4()
        original = Reminder(
            id=reminder_id,
            content="Test",
            due_date=date(2025, 11, 21),  # Friday
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
        )
        snoozed = Reminder(
            id=reminder_id,
            content="Test",
            due_date=date(2025, 11, 24),  # Monday
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
        )

        mock_repository.get_by_id.return_value = original
        mock_repository.update.return_value = snoozed

        service.snooze_reminder(reminder_id, SnoozeStrategy.NEXT_WORKING_DAY)

        mock_repository.update.assert_called_once()
        updated_reminder = mock_repository.update.call_args[0][0]
        # Due date should be next working day from today (not from original due date)
        assert updated_reminder.status == ReminderStatus.PENDING

    def test_snooze_reminder_early_next_week(self, service, mock_repository):
        """Test snoozing reminder to early next week."""
        reminder_id = uuid4()
        original = Reminder(
            id=reminder_id,
            content="Test",
            due_date=date(2025, 11, 21),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
        )
        snoozed = Reminder(
            id=reminder_id,
            content="Test",
            due_date=date(2025, 11, 24),  # Next Monday
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
        )

        mock_repository.get_by_id.return_value = original
        mock_repository.update.return_value = snoozed

        service.snooze_reminder(reminder_id, SnoozeStrategy.EARLY_NEXT_WEEK)

        mock_repository.update.assert_called_once()

    def test_snooze_reminder_specific_date(self, service, mock_repository):
        """Test snoozing reminder to specific date."""
        reminder_id = uuid4()
        specific_date = date(2025, 12, 1)
        original = Reminder(
            id=reminder_id,
            content="Test",
            due_date=date(2025, 11, 21),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
        )
        snoozed = Reminder(
            id=reminder_id,
            content="Test",
            due_date=specific_date,
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
        )

        mock_repository.get_by_id.return_value = original
        mock_repository.update.return_value = snoozed

        service.snooze_reminder(reminder_id, SnoozeStrategy.SPECIFIC_DATE, specific_date)

        mock_repository.update.assert_called_once()
        updated_reminder = mock_repository.update.call_args[0][0]
        assert updated_reminder.due_date == specific_date

    def test_snooze_reminder_specific_date_missing(self, service, mock_repository):
        """Test snoozing to specific date without providing date raises error."""
        reminder_id = uuid4()
        original = Reminder(
            id=reminder_id,
            content="Test",
            due_date=date(2025, 11, 21),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
        )

        mock_repository.get_by_id.return_value = original

        with pytest.raises(InvalidDateError):
            service.snooze_reminder(reminder_id, SnoozeStrategy.SPECIFIC_DATE)

    def test_snooze_reminder_not_found(self, service, mock_repository):
        """Test snoozing a non-existent reminder raises error."""
        reminder_id = uuid4()
        mock_repository.get_by_id.return_value = None

        with pytest.raises(ReminderNotFoundError):
            service.snooze_reminder(reminder_id, SnoozeStrategy.NEXT_WORKING_DAY)

    def test_get_dashboard_data(self, service, mock_repository):
        """Test getting dashboard data groups reminders correctly."""
        from datetime import timedelta

        today = date.today()
        yesterday = today - timedelta(days=1)
        next_week = today + timedelta(days=7)

        overdue = Reminder(
            id=uuid4(),
            content="Overdue",
            due_date=yesterday,
            status=ReminderStatus.PENDING,
            created_at=datetime.now() - timedelta(days=2),
        )
        due_today = Reminder(
            id=uuid4(),
            content="Due today",
            due_date=today,
            status=ReminderStatus.PENDING,
            created_at=datetime.now(),
        )
        upcoming = Reminder(
            id=uuid4(),
            content="Upcoming",
            due_date=next_week,
            status=ReminderStatus.PENDING,
            created_at=datetime.now(),
        )
        completed = Reminder(
            id=uuid4(),
            content="Completed",
            due_date=yesterday,
            status=ReminderStatus.COMPLETED,
            created_at=datetime.now() - timedelta(days=2),
        )

        mock_repository.get_all.return_value = [overdue, due_today, upcoming, completed]

        result = service.get_dashboard_data()

        assert len(result["overdue"]) == 1
        assert overdue in result["overdue"]

        assert len(result["today"]) == 1
        assert due_today in result["today"]

        # Upcoming should be grouped by week
        assert len(result["upcoming_by_week"]) > 0

        # Completed should not appear anywhere
        all_reminders = result["overdue"] + result["today"]
        for week_reminders in result["upcoming_by_week"].values():
            all_reminders.extend(week_reminders)
        assert completed not in all_reminders


class TestReminderServicePriority:
    """Test suite for ReminderService priority handling."""

    @pytest.fixture
    def mock_repository(self):
        """Provide a mock repository."""
        return Mock()

    @pytest.fixture
    def settings(self):
        """Provide test settings."""
        return Settings(default_creation_strategy=SnoozeStrategy.EARLY_NEXT_WEEK)

    @pytest.fixture
    def service(self, mock_repository, settings):
        """Provide a service instance with mocked dependencies."""
        return ReminderService(repository=mock_repository, settings=settings)

    def test_create_reminder_with_priority(self, service, mock_repository):
        """Test creating a reminder with explicit priority."""
        content = "High priority task"
        due_date = date(2025, 11, 25)
        priority = ReminderPriority.HIGH

        expected_reminder = Reminder(
            id=uuid4(),
            content=content,
            due_date=due_date,
            status=ReminderStatus.PENDING,
            created_at=datetime.now(),
            priority=priority,
        )
        mock_repository.create.return_value = expected_reminder

        result = service.create_reminder(content, due_date, priority)

        assert result == expected_reminder
        mock_repository.create.assert_called_once()
        created_reminder = mock_repository.create.call_args[0][0]
        assert created_reminder.priority == ReminderPriority.HIGH

    def test_create_reminder_without_priority_defaults_to_normal(self, service, mock_repository):
        """Test creating a reminder without priority defaults to NORMAL."""
        content = "Normal priority task"
        due_date = date(2025, 11, 25)

        expected_reminder = Reminder(
            id=uuid4(),
            content=content,
            due_date=due_date,
            status=ReminderStatus.PENDING,
            created_at=datetime.now(),
            priority=ReminderPriority.NORMAL,
        )
        mock_repository.create.return_value = expected_reminder

        service.create_reminder(content, due_date)

        mock_repository.create.assert_called_once()
        created_reminder = mock_repository.create.call_args[0][0]
        assert created_reminder.priority == ReminderPriority.NORMAL

    def test_complete_reminder_preserves_priority(self, service, mock_repository):
        """Test that completing a reminder preserves its priority."""
        reminder_id = uuid4()
        original = Reminder(
            id=reminder_id,
            content="High priority",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
            priority=ReminderPriority.HIGH,
        )
        completed = Reminder(
            id=reminder_id,
            content="High priority",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.COMPLETED,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
            priority=ReminderPriority.HIGH,
            completed_at=datetime(2025, 11, 25, 14, 30, 0),
        )

        mock_repository.get_by_id.return_value = original
        mock_repository.update.return_value = completed

        service.complete_reminder(reminder_id)

        updated_reminder = mock_repository.update.call_args[0][0]
        assert updated_reminder.priority == ReminderPriority.HIGH

    def test_snooze_reminder_preserves_priority(self, service, mock_repository):
        """Test that snoozing a reminder preserves its priority."""
        reminder_id = uuid4()
        original = Reminder(
            id=reminder_id,
            content="Low priority",
            due_date=date(2025, 11, 21),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
            priority=ReminderPriority.LOW,
        )
        snoozed = Reminder(
            id=reminder_id,
            content="Low priority",
            due_date=date(2025, 11, 24),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
            priority=ReminderPriority.LOW,
        )

        mock_repository.get_by_id.return_value = original
        mock_repository.update.return_value = snoozed

        service.snooze_reminder(reminder_id, SnoozeStrategy.NEXT_WORKING_DAY)

        updated_reminder = mock_repository.update.call_args[0][0]
        assert updated_reminder.priority == ReminderPriority.LOW

    def test_dashboard_sorts_by_priority(self, service, mock_repository):
        """Test that dashboard data is sorted by priority (HIGH first)."""
        today = date.today()

        low_priority = Reminder(
            id=uuid4(),
            content="Low priority",
            due_date=today,
            status=ReminderStatus.PENDING,
            created_at=datetime.now(),
            priority=ReminderPriority.LOW,
        )
        normal_priority = Reminder(
            id=uuid4(),
            content="Normal priority",
            due_date=today,
            status=ReminderStatus.PENDING,
            created_at=datetime.now(),
            priority=ReminderPriority.NORMAL,
        )
        high_priority = Reminder(
            id=uuid4(),
            content="High priority",
            due_date=today,
            status=ReminderStatus.PENDING,
            created_at=datetime.now(),
            priority=ReminderPriority.HIGH,
        )

        # Return in non-priority order
        mock_repository.get_all.return_value = [low_priority, normal_priority, high_priority]

        result = service.get_dashboard_data()

        # Should be sorted: HIGH, NORMAL, LOW
        assert result["today"][0].priority == ReminderPriority.HIGH
        assert result["today"][1].priority == ReminderPriority.NORMAL
        assert result["today"][2].priority == ReminderPriority.LOW

    def test_sort_by_priority_helper(self, service, mock_repository):
        """Test the _sort_by_priority helper method."""
        reminders = [
            Reminder(
                id=uuid4(),
                content="Low",
                due_date=date(2025, 11, 25),
                status=ReminderStatus.PENDING,
                created_at=datetime.now(),
                priority=ReminderPriority.LOW,
            ),
            Reminder(
                id=uuid4(),
                content="High",
                due_date=date(2025, 11, 25),
                status=ReminderStatus.PENDING,
                created_at=datetime.now(),
                priority=ReminderPriority.HIGH,
            ),
            Reminder(
                id=uuid4(),
                content="Normal",
                due_date=date(2025, 11, 25),
                status=ReminderStatus.PENDING,
                created_at=datetime.now(),
                priority=ReminderPriority.NORMAL,
            ),
        ]

        sorted_reminders = service._sort_by_priority(reminders)

        assert sorted_reminders[0].priority == ReminderPriority.HIGH
        assert sorted_reminders[1].priority == ReminderPriority.NORMAL
        assert sorted_reminders[2].priority == ReminderPriority.LOW


class TestReminderServiceWeekGrouping:
    """Test suite for ReminderService week/day grouping methods."""

    @pytest.fixture
    def mock_repository(self):
        """Provide a mock repository."""
        return Mock()

    @pytest.fixture
    def settings(self):
        """Provide test settings."""
        return Settings(default_creation_strategy=SnoozeStrategy.EARLY_NEXT_WEEK)

    @pytest.fixture
    def service(self, mock_repository, settings):
        """Provide a service instance with mocked dependencies."""
        return ReminderService(repository=mock_repository, settings=settings)

    def test_get_week_boundaries_monday(self, service, mock_repository):
        """Test week boundaries when reference date is Monday."""
        # Monday Feb 2, 2026
        reference = date(2026, 2, 2)
        monday, sunday = service._get_week_boundaries(reference)

        assert monday == date(2026, 2, 2)  # Same day (Monday)
        assert sunday == date(2026, 2, 8)  # Following Sunday

    def test_get_week_boundaries_wednesday(self, service, mock_repository):
        """Test week boundaries when reference date is Wednesday."""
        # Wednesday Feb 4, 2026
        reference = date(2026, 2, 4)
        monday, sunday = service._get_week_boundaries(reference)

        assert monday == date(2026, 2, 2)  # Previous Monday
        assert sunday == date(2026, 2, 8)  # Following Sunday

    def test_get_week_boundaries_sunday(self, service, mock_repository):
        """Test week boundaries when reference date is Sunday."""
        # Sunday Feb 8, 2026
        reference = date(2026, 2, 8)
        monday, sunday = service._get_week_boundaries(reference)

        assert monday == date(2026, 2, 2)  # Previous Monday
        assert sunday == date(2026, 2, 8)  # Same day (Sunday)

    def test_group_by_day_this_week(self, service, mock_repository):
        """Test grouping reminders by day for current week."""
        # Today is Monday Feb 2, 2026
        today = date(2026, 2, 2)

        tuesday_reminder = Reminder(
            id=uuid4(),
            content="Tuesday task",
            due_date=date(2026, 2, 3),  # Tuesday
            status=ReminderStatus.PENDING,
            created_at=datetime.now(),
        )
        wednesday_reminder = Reminder(
            id=uuid4(),
            content="Wednesday task",
            due_date=date(2026, 2, 4),  # Wednesday
            status=ReminderStatus.PENDING,
            created_at=datetime.now(),
        )
        friday_reminder = Reminder(
            id=uuid4(),
            content="Friday task",
            due_date=date(2026, 2, 6),  # Friday
            status=ReminderStatus.PENDING,
            created_at=datetime.now(),
        )

        reminders = [wednesday_reminder, tuesday_reminder, friday_reminder]
        result = service._group_by_day_this_week(reminders, today)

        # Should be ordered chronologically
        assert list(result.keys()) == ["Tuesday", "Wednesday", "Friday"]
        assert len(result["Tuesday"]) == 1
        assert len(result["Wednesday"]) == 1
        assert len(result["Friday"]) == 1

    def test_group_by_day_this_week_sorts_by_priority(self, service, mock_repository):
        """Test that reminders within each day are sorted by priority."""
        today = date(2026, 2, 2)

        low_priority = Reminder(
            id=uuid4(),
            content="Low priority",
            due_date=date(2026, 2, 3),  # Tuesday
            status=ReminderStatus.PENDING,
            created_at=datetime.now(),
            priority=ReminderPriority.LOW,
        )
        high_priority = Reminder(
            id=uuid4(),
            content="High priority",
            due_date=date(2026, 2, 3),  # Tuesday
            status=ReminderStatus.PENDING,
            created_at=datetime.now(),
            priority=ReminderPriority.HIGH,
        )

        reminders = [low_priority, high_priority]
        result = service._group_by_day_this_week(reminders, today)

        assert result["Tuesday"][0].priority == ReminderPriority.HIGH
        assert result["Tuesday"][1].priority == ReminderPriority.LOW

    def test_dashboard_this_week_by_day(self, service, mock_repository):
        """Test that dashboard returns this_week_by_day for current week reminders."""
        from datetime import timedelta

        today = date.today()
        _, week_end = service._get_week_boundaries(today)

        # Create reminder for later this week (if there are days remaining)
        days_until_sunday = (week_end - today).days
        if days_until_sunday > 0:
            this_week_date = today + timedelta(days=1)
        else:
            # If today is Sunday, this week will be empty
            this_week_date = today + timedelta(days=1)  # Goes to next week

        this_week_reminder = Reminder(
            id=uuid4(),
            content="This week",
            due_date=this_week_date,
            status=ReminderStatus.PENDING,
            created_at=datetime.now(),
        )

        next_week_reminder = Reminder(
            id=uuid4(),
            content="Next week",
            due_date=week_end + timedelta(days=1),  # Monday next week
            status=ReminderStatus.PENDING,
            created_at=datetime.now(),
        )

        mock_repository.get_all.return_value = [this_week_reminder, next_week_reminder]

        result = service.get_dashboard_data()

        # Check structure
        assert "this_week_by_day" in result
        assert "upcoming_by_week" in result
        assert "calendar_view" in result

        # Next week reminder should be in upcoming_by_week
        all_upcoming_reminders = []
        for week_reminders in result["upcoming_by_week"].values():
            all_upcoming_reminders.extend(week_reminders)
        assert next_week_reminder in all_upcoming_reminders

    def test_dashboard_separates_this_week_from_future(self, service, mock_repository):
        """Test that dashboard correctly separates this week from future weeks."""
        from datetime import timedelta

        today = date.today()
        _, week_end = service._get_week_boundaries(today)

        # Reminder for this Sunday (end of week)
        sunday_reminder = Reminder(
            id=uuid4(),
            content="Sunday task",
            due_date=week_end,
            status=ReminderStatus.PENDING,
            created_at=datetime.now(),
        )

        # Reminder for next Monday (start of next week)
        next_monday_reminder = Reminder(
            id=uuid4(),
            content="Next Monday task",
            due_date=week_end + timedelta(days=1),
            status=ReminderStatus.PENDING,
            created_at=datetime.now(),
        )

        mock_repository.get_all.return_value = [sunday_reminder, next_monday_reminder]

        result = service.get_dashboard_data()

        # Sunday should be in this_week_by_day (if it's after today)
        all_this_week = []
        for day_reminders in result["this_week_by_day"].values():
            all_this_week.extend(day_reminders)

        # Next Monday should be in upcoming_by_week
        all_future = []
        for week_reminders in result["upcoming_by_week"].values():
            all_future.extend(week_reminders)

        if week_end > today:
            assert sunday_reminder in all_this_week
        assert next_monday_reminder in all_future

    def test_build_calendar_view_structure(self, service, mock_repository):
        """Test that calendar view returns structure with 3 weeks."""
        today = date(2026, 2, 2)  # Monday
        reminders: list[Reminder] = []

        result = service._build_calendar_view(reminders, today)

        # Should have 3 weeks
        assert len(result) == 3
        assert result[0]["week_label"] == "This Week"
        assert result[1]["week_label"] == "Next Week"
        assert result[2]["week_label"] == "Week After"

        # Each week should have 7 days
        for week in result:
            assert len(week["days"]) == 7
            assert week["days"][0]["day_name"] == "Mon"
            assert week["days"][6]["day_name"] == "Sun"

        # Check day structure
        for week in result:
            for day in week["days"]:
                assert "day_name" in day
                assert "day_num" in day
                assert "date" in day
                assert "is_past" in day
                assert "is_today" in day
                assert "priorities" in day
                # Should have all priority keys including COMPLETED
                assert "HIGH" in day["priorities"]
                assert "NORMAL" in day["priorities"]
                assert "LOW" in day["priorities"]
                assert "COMPLETED" in day["priorities"]

    def test_build_calendar_view_priority_counts(self, service, mock_repository):
        """Test that calendar view correctly counts priorities per day."""
        today = date(2026, 2, 2)  # Monday
        monday, _ = service._get_week_boundaries(today)

        tuesday = monday + timedelta(days=1)
        next_monday = monday + timedelta(days=7)

        reminders = [
            Reminder(
                id=uuid4(),
                content="High priority",
                due_date=tuesday,
                status=ReminderStatus.PENDING,
                created_at=datetime.now(),
                priority=ReminderPriority.HIGH,
            ),
            Reminder(
                id=uuid4(),
                content="Normal priority",
                due_date=tuesday,
                status=ReminderStatus.PENDING,
                created_at=datetime.now(),
                priority=ReminderPriority.NORMAL,
            ),
            Reminder(
                id=uuid4(),
                content="Next week task",
                due_date=next_monday,
                status=ReminderStatus.PENDING,
                created_at=datetime.now(),
                priority=ReminderPriority.LOW,
            ),
        ]

        result = service._build_calendar_view(reminders, today)

        # Find Tuesday in This Week (week 0, day 1)
        tuesday_data = result[0]["days"][1]
        assert tuesday_data["priorities"]["HIGH"] == 1
        assert tuesday_data["priorities"]["NORMAL"] == 1
        assert tuesday_data["priorities"]["LOW"] == 0

        # Find Monday in Next Week (week 1, day 0)
        next_monday_data = result[1]["days"][0]
        assert next_monday_data["priorities"]["LOW"] == 1

    def test_build_calendar_view_is_today_flag(self, service, mock_repository):
        """Test that is_today flag is correctly set."""
        today = date(2026, 2, 2)  # Monday
        reminders: list[Reminder] = []

        result = service._build_calendar_view(reminders, today)

        # Monday in This Week should be marked as today
        assert result[0]["days"][0]["is_today"] is True
        assert result[0]["days"][0]["date"] == today

        # All other days should not be today
        for day in result[0]["days"][1:]:
            assert day["is_today"] is False
        for week in result[1:]:
            for day in week["days"]:
                assert day["is_today"] is False

    def test_build_calendar_view_is_past_flag(self, service, mock_repository):
        """Test that is_past flag is correctly set."""
        today = date(2026, 2, 4)  # Wednesday
        reminders: list[Reminder] = []

        result = service._build_calendar_view(reminders, today)

        # Monday and Tuesday should be past
        assert result[0]["days"][0]["is_past"] is True  # Monday
        assert result[0]["days"][1]["is_past"] is True  # Tuesday
        assert result[0]["days"][2]["is_past"] is False  # Wednesday (today)
        assert result[0]["days"][3]["is_past"] is False  # Thursday

        # Future weeks should not have any past days
        for week in result[1:]:
            for day in week["days"]:
                assert day["is_past"] is False

    def test_build_calendar_view_day_numbers(self, service, mock_repository):
        """Test that day numbers are correct."""
        today = date(2026, 2, 2)  # Monday Feb 2
        reminders: list[Reminder] = []

        result = service._build_calendar_view(reminders, today)

        # This Week: Feb 2-8
        assert result[0]["days"][0]["day_num"] == 2  # Monday
        assert result[0]["days"][6]["day_num"] == 8  # Sunday

        # Next Week: Feb 9-15
        assert result[1]["days"][0]["day_num"] == 9  # Monday
        assert result[1]["days"][6]["day_num"] == 15  # Sunday

        # Week After: Feb 16-22
        assert result[2]["days"][0]["day_num"] == 16  # Monday
        assert result[2]["days"][6]["day_num"] == 22  # Sunday

    def test_build_calendar_view_completed_reminders(self, service, mock_repository):
        """Test that calendar view correctly counts completed reminders."""
        today = date(2026, 2, 2)  # Monday
        monday, _ = service._get_week_boundaries(today)
        tuesday = monday + timedelta(days=1)

        reminders = [
            Reminder(
                id=uuid4(),
                content="Pending task",
                due_date=tuesday,
                status=ReminderStatus.PENDING,
                created_at=datetime.now(),
                priority=ReminderPriority.HIGH,
            ),
            Reminder(
                id=uuid4(),
                content="Completed task",
                due_date=tuesday,
                status=ReminderStatus.COMPLETED,
                created_at=datetime.now(),
                priority=ReminderPriority.NORMAL,
                completed_at=datetime.now(),
            ),
            Reminder(
                id=uuid4(),
                content="Another completed",
                due_date=tuesday,
                status=ReminderStatus.COMPLETED,
                created_at=datetime.now(),
                priority=ReminderPriority.HIGH,
                completed_at=datetime.now(),
            ),
        ]

        result = service._build_calendar_view(reminders, today)

        # Find Tuesday (week 0, day 1)
        tuesday_data = result[0]["days"][1]
        assert tuesday_data["priorities"]["HIGH"] == 1  # Only pending HIGH
        assert tuesday_data["priorities"]["COMPLETED"] == 2  # Both completed

    def test_build_calendar_view_overdue_aggregated_into_today(self, service, mock_repository):
        """Test that overdue pending reminders are counted in today's cell."""
        today = date(2026, 2, 4)  # Wednesday
        monday, _ = service._get_week_boundaries(today)

        # Overdue reminders (due before today, still pending)
        last_friday = today - timedelta(days=4)
        yesterday = today - timedelta(days=1)

        reminders = [
            Reminder(
                id=uuid4(),
                content="Overdue high",
                due_date=last_friday,
                status=ReminderStatus.PENDING,
                created_at=datetime.now(),
                priority=ReminderPriority.HIGH,
            ),
            Reminder(
                id=uuid4(),
                content="Overdue normal",
                due_date=yesterday,
                status=ReminderStatus.PENDING,
                created_at=datetime.now(),
                priority=ReminderPriority.NORMAL,
            ),
            Reminder(
                id=uuid4(),
                content="Due today",
                due_date=today,
                status=ReminderStatus.PENDING,
                created_at=datetime.now(),
                priority=ReminderPriority.HIGH,
            ),
        ]

        result = service._build_calendar_view(reminders, today)

        # Wednesday (today) is day index 2 in This Week
        today_data = result[0]["days"][2]
        assert today_data["is_today"] is True
        # Should include overdue HIGH (1) + due today HIGH (1) = 2
        assert today_data["priorities"]["HIGH"] == 2
        # Should include overdue NORMAL (1)
        assert today_data["priorities"]["NORMAL"] == 1

        # Past days should NOT have the overdue items (they were aggregated to today)
        monday_data = result[0]["days"][0]
        assert monday_data["priorities"]["HIGH"] == 0
        assert monday_data["priorities"]["NORMAL"] == 0
        tuesday_data = result[0]["days"][1]
        assert tuesday_data["priorities"]["HIGH"] == 0
        assert tuesday_data["priorities"]["NORMAL"] == 0

    def test_build_calendar_view_overdue_completed_stay_on_original_date(self, service, mock_repository):
        """Test that completed reminders from past dates stay on their original date."""
        today = date(2026, 2, 4)  # Wednesday
        monday, _ = service._get_week_boundaries(today)
        tuesday = monday + timedelta(days=1)

        reminders = [
            Reminder(
                id=uuid4(),
                content="Completed on past date",
                due_date=tuesday,
                status=ReminderStatus.COMPLETED,
                created_at=datetime.now(),
                priority=ReminderPriority.NORMAL,
                completed_at=datetime.now(),
            ),
        ]

        result = service._build_calendar_view(reminders, today)

        # Tuesday (past, day index 1) should still show the completed item
        tuesday_data = result[0]["days"][1]
        assert tuesday_data["priorities"]["COMPLETED"] == 1

        # Today should NOT have the completed item
        today_data = result[0]["days"][2]
        assert today_data["priorities"]["COMPLETED"] == 0

    def test_build_calendar_view_overdue_from_before_calendar_range(self, service, mock_repository):
        """Test that overdue items from before the calendar range are aggregated to today."""
        today = date(2026, 2, 4)  # Wednesday

        # An overdue item from 2 weeks ago (well before monday_this_week)
        old_overdue = today - timedelta(days=14)

        reminders = [
            Reminder(
                id=uuid4(),
                content="Old overdue",
                due_date=old_overdue,
                status=ReminderStatus.PENDING,
                created_at=datetime.now(),
                priority=ReminderPriority.LOW,
            ),
        ]

        result = service._build_calendar_view(reminders, today)

        # Today (Wednesday, day index 2) should include the old overdue item
        today_data = result[0]["days"][2]
        assert today_data["priorities"]["LOW"] == 1


class TestReminderServiceUpdate:
    """Test suite for ReminderService update_reminder method."""

    @pytest.fixture
    def mock_repository(self):
        """Provide a mock repository."""
        return Mock()

    @pytest.fixture
    def settings(self):
        """Provide test settings."""
        return Settings(default_creation_strategy=SnoozeStrategy.EARLY_NEXT_WEEK)

    @pytest.fixture
    def service(self, mock_repository, settings):
        """Provide a service instance with mocked dependencies."""
        return ReminderService(repository=mock_repository, settings=settings)

    def test_update_reminder_content_only(self, service, mock_repository):
        """Test updating only the content of a reminder."""
        reminder_id = uuid4()
        original = Reminder(
            id=reminder_id,
            content="Original content",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
            priority=ReminderPriority.NORMAL,
        )
        updated = Reminder(
            id=reminder_id,
            content="Updated content",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
            priority=ReminderPriority.NORMAL,
        )

        mock_repository.get_by_id.return_value = original
        mock_repository.update.return_value = updated

        result = service.update_reminder(reminder_id, content="Updated content")

        assert result.content == "Updated content"
        mock_repository.get_by_id.assert_called_once_with(reminder_id)
        mock_repository.update.assert_called_once()
        updated_reminder = mock_repository.update.call_args[0][0]
        assert updated_reminder.content == "Updated content"
        assert updated_reminder.priority == ReminderPriority.NORMAL  # Unchanged

    def test_update_reminder_priority_only(self, service, mock_repository):
        """Test updating only the priority of a reminder."""
        reminder_id = uuid4()
        original = Reminder(
            id=reminder_id,
            content="Test content",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
            priority=ReminderPriority.NORMAL,
        )
        updated = Reminder(
            id=reminder_id,
            content="Test content",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
            priority=ReminderPriority.HIGH,
        )

        mock_repository.get_by_id.return_value = original
        mock_repository.update.return_value = updated

        result = service.update_reminder(reminder_id, priority=ReminderPriority.HIGH)

        assert result.priority == ReminderPriority.HIGH
        mock_repository.update.assert_called_once()
        updated_reminder = mock_repository.update.call_args[0][0]
        assert updated_reminder.priority == ReminderPriority.HIGH
        assert updated_reminder.content == "Test content"  # Unchanged

    def test_update_reminder_content_and_priority(self, service, mock_repository):
        """Test updating both content and priority of a reminder."""
        reminder_id = uuid4()
        original = Reminder(
            id=reminder_id,
            content="Original content",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
            priority=ReminderPriority.LOW,
        )
        updated = Reminder(
            id=reminder_id,
            content="New content",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
            priority=ReminderPriority.HIGH,
        )

        mock_repository.get_by_id.return_value = original
        mock_repository.update.return_value = updated

        result = service.update_reminder(reminder_id, content="New content", priority=ReminderPriority.HIGH)

        assert result.content == "New content"
        assert result.priority == ReminderPriority.HIGH
        mock_repository.update.assert_called_once()
        updated_reminder = mock_repository.update.call_args[0][0]
        assert updated_reminder.content == "New content"
        assert updated_reminder.priority == ReminderPriority.HIGH

    def test_update_reminder_not_found(self, service, mock_repository):
        """Test updating a non-existent reminder raises error."""
        reminder_id = uuid4()
        mock_repository.get_by_id.return_value = None

        with pytest.raises(ReminderNotFoundError):
            service.update_reminder(reminder_id, content="New content")

    def test_update_completed_reminder_raises_error(self, service, mock_repository):
        """Test updating a completed reminder raises error."""
        reminder_id = uuid4()
        completed = Reminder(
            id=reminder_id,
            content="Completed reminder",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.COMPLETED,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
            priority=ReminderPriority.NORMAL,
            completed_at=datetime(2025, 11, 25, 14, 30, 0),
        )

        mock_repository.get_by_id.return_value = completed

        with pytest.raises(ValueError, match="Cannot edit a completed reminder"):
            service.update_reminder(reminder_id, content="New content")

    def test_update_reminder_preserves_other_fields(self, service, mock_repository):
        """Test that update preserves due_date, status, created_at, and completed_at."""
        reminder_id = uuid4()
        created_at = datetime(2025, 11, 21, 10, 0, 0)
        due_date = date(2025, 11, 25)
        original = Reminder(
            id=reminder_id,
            content="Original",
            due_date=due_date,
            status=ReminderStatus.PENDING,
            created_at=created_at,
            priority=ReminderPriority.LOW,
            completed_at=None,
        )
        updated = Reminder(
            id=reminder_id,
            content="Updated",
            due_date=due_date,
            status=ReminderStatus.PENDING,
            created_at=created_at,
            priority=ReminderPriority.HIGH,
            completed_at=None,
        )

        mock_repository.get_by_id.return_value = original
        mock_repository.update.return_value = updated

        service.update_reminder(reminder_id, content="Updated", priority=ReminderPriority.HIGH)

        updated_reminder = mock_repository.update.call_args[0][0]
        assert updated_reminder.id == reminder_id
        assert updated_reminder.due_date == due_date
        assert updated_reminder.status == ReminderStatus.PENDING
        assert updated_reminder.created_at == created_at
        assert updated_reminder.completed_at is None


class TestReminderServiceDelete:
    """Test suite for ReminderService delete_reminder method."""

    @pytest.fixture
    def mock_repository(self):
        """Provide a mock repository."""
        return Mock()

    @pytest.fixture
    def settings(self):
        """Provide test settings."""
        return Settings(default_creation_strategy=SnoozeStrategy.EARLY_NEXT_WEEK)

    @pytest.fixture
    def service(self, mock_repository, settings):
        """Provide a service instance with mocked dependencies."""
        return ReminderService(repository=mock_repository, settings=settings)

    def test_delete_existing_reminder(self, service, mock_repository):
        """Test deleting an existing reminder succeeds."""
        reminder_id = uuid4()
        mock_repository.delete.return_value = True

        result = service.delete_reminder(reminder_id)

        assert result is True
        mock_repository.delete.assert_called_once_with(reminder_id)

    def test_delete_nonexistent_reminder_raises_error(self, service, mock_repository):
        """Test deleting a non-existent reminder raises ReminderNotFoundError."""
        reminder_id = uuid4()
        mock_repository.delete.return_value = False

        with pytest.raises(ReminderNotFoundError):
            service.delete_reminder(reminder_id)


class TestReminderServiceSearch:
    """Test suite for ReminderService search/filtering functionality."""

    @pytest.fixture
    def mock_repository(self):
        """Provide a mock repository."""
        return Mock()

    @pytest.fixture
    def settings(self):
        """Provide test settings."""
        return Settings(default_creation_strategy=SnoozeStrategy.EARLY_NEXT_WEEK)

    @pytest.fixture
    def service(self, mock_repository, settings):
        """Provide a service instance with mocked dependencies."""
        return ReminderService(repository=mock_repository, settings=settings)

    def _make_reminder(
        self,
        content: str,
        due_date: date | None = None,
        status: ReminderStatus = ReminderStatus.PENDING,
        priority: ReminderPriority = ReminderPriority.NORMAL,
        completed_at: datetime | None = None,
    ) -> Reminder:
        """Helper to create a reminder with minimal boilerplate."""
        return Reminder(
            id=uuid4(),
            content=content,
            due_date=due_date or date.today(),
            status=status,
            created_at=datetime(2026, 1, 1, 10, 0, 0),
            priority=priority,
            completed_at=completed_at,
        )

    def test_no_query_returns_normal_dashboard(self, service, mock_repository):
        """Test that None query returns normal dashboard without completed section."""
        today = date.today()
        reminder = self._make_reminder("Test task", due_date=today)
        mock_repository.get_all.return_value = [reminder]

        result = service.get_dashboard_data(query=None)

        assert result["search_query"] is None
        assert result["total_results"] == 0
        assert result["completed"] == []

    def test_empty_query_returns_normal_dashboard(self, service, mock_repository):
        """Test that empty string query returns normal dashboard."""
        today = date.today()
        reminder = self._make_reminder("Test task", due_date=today)
        mock_repository.get_all.return_value = [reminder]

        result = service.get_dashboard_data(query="")

        assert result["search_query"] is None
        assert result["total_results"] == 0
        assert result["completed"] == []

    def test_whitespace_query_returns_normal_dashboard(self, service, mock_repository):
        """Test that whitespace-only query returns normal dashboard."""
        today = date.today()
        reminder = self._make_reminder("Test task", due_date=today)
        mock_repository.get_all.return_value = [reminder]

        result = service.get_dashboard_data(query="   ")

        assert result["search_query"] is None
        assert result["total_results"] == 0
        assert result["completed"] == []

    def test_search_case_insensitive_match(self, service, mock_repository):
        """Test that search is case-insensitive."""
        today = date.today()
        reminder = self._make_reminder("Review Q4 Metrics", due_date=today)
        mock_repository.get_all.return_value = [reminder]

        result = service.get_dashboard_data(query="review q4")

        assert result["search_query"] == "review q4"
        assert result["total_results"] == 1
        assert reminder in result["today"]

    def test_search_partial_match(self, service, mock_repository):
        """Test that search matches partial content."""
        today = date.today()
        reminder = self._make_reminder("Review Q4 performance metrics", due_date=today)
        mock_repository.get_all.return_value = [reminder]

        result = service.get_dashboard_data(query="Q4")

        assert result["total_results"] == 1
        assert reminder in result["today"]

    def test_search_no_match_returns_empty(self, service, mock_repository):
        """Test that non-matching query returns empty sections."""
        today = date.today()
        reminder = self._make_reminder("Review Q4 metrics", due_date=today)
        mock_repository.get_all.return_value = [reminder]

        result = service.get_dashboard_data(query="nonexistent")

        assert result["search_query"] == "nonexistent"
        assert result["total_results"] == 0
        assert result["overdue"] == []
        assert result["today"] == []
        assert result["completed"] == []
        assert result["this_week_by_day"] == {}
        assert result["upcoming_by_week"] == {}

    def test_search_includes_completed_reminders(self, service, mock_repository):
        """Test that search results include matching completed reminders."""
        today = date.today()
        yesterday = today - timedelta(days=1)

        pending = self._make_reminder("Budget review", due_date=today)
        completed = self._make_reminder(
            "Budget report submitted",
            due_date=yesterday,
            status=ReminderStatus.COMPLETED,
            completed_at=datetime(2026, 2, 8, 14, 0, 0),
        )
        unrelated = self._make_reminder("Unrelated task", due_date=today)

        mock_repository.get_all.return_value = [pending, completed, unrelated]

        result = service.get_dashboard_data(query="budget")

        assert result["total_results"] == 2
        assert pending in result["today"]
        assert completed in result["completed"]
        assert unrelated not in result["today"]

    def test_search_completed_sorted_by_completed_at_desc(self, service, mock_repository):
        """Test that completed results are sorted by completed_at descending."""
        today = date.today()

        older_completed = self._make_reminder(
            "Budget task 1",
            due_date=today - timedelta(days=5),
            status=ReminderStatus.COMPLETED,
            completed_at=datetime(2026, 2, 1, 10, 0, 0),
        )
        newer_completed = self._make_reminder(
            "Budget task 2",
            due_date=today - timedelta(days=2),
            status=ReminderStatus.COMPLETED,
            completed_at=datetime(2026, 2, 7, 10, 0, 0),
        )

        mock_repository.get_all.return_value = [older_completed, newer_completed]

        result = service.get_dashboard_data(query="budget")

        assert len(result["completed"]) == 2
        # Newer first
        assert result["completed"][0] == newer_completed
        assert result["completed"][1] == older_completed

    def test_search_hides_calendar_view(self, service, mock_repository):
        """Test that calendar view is empty when searching."""
        today = date.today()
        reminder = self._make_reminder("Test task", due_date=today)
        mock_repository.get_all.return_value = [reminder]

        result = service.get_dashboard_data(query="test")

        assert result["calendar_view"] == []

    def test_search_preserves_section_grouping(self, service, mock_repository):
        """Test that search results preserve time-based section grouping."""
        today = date.today()
        yesterday = today - timedelta(days=1)
        next_week = today + timedelta(days=8)

        overdue_match = self._make_reminder("Budget overdue", due_date=yesterday)
        today_match = self._make_reminder("Budget today", due_date=today)
        future_match = self._make_reminder("Budget next week", due_date=next_week)
        no_match = self._make_reminder("Unrelated task", due_date=today)

        mock_repository.get_all.return_value = [overdue_match, today_match, future_match, no_match]

        result = service.get_dashboard_data(query="budget")

        assert result["total_results"] == 3
        assert overdue_match in result["overdue"]
        assert today_match in result["today"]
        assert no_match not in result["today"]

        # future_match should be in upcoming_by_week
        all_upcoming = []
        for week_reminders in result["upcoming_by_week"].values():
            all_upcoming.extend(week_reminders)
        assert future_match in all_upcoming

    def test_search_query_is_stripped(self, service, mock_repository):
        """Test that leading/trailing whitespace is stripped from query."""
        today = date.today()
        reminder = self._make_reminder("Budget review", due_date=today)
        mock_repository.get_all.return_value = [reminder]

        result = service.get_dashboard_data(query="  budget  ")

        assert result["search_query"] == "budget"
        assert result["total_results"] == 1

    def test_filter_by_query_helper(self, service, mock_repository):
        """Test the _filter_by_query helper method directly."""
        reminders = [
            self._make_reminder("Review Q4 budget"),
            self._make_reminder("Submit report"),
            self._make_reminder("Budget meeting prep"),
        ]

        filtered = service._filter_by_query(reminders, "budget")

        assert len(filtered) == 2
        assert filtered[0].content == "Review Q4 budget"
        assert filtered[1].content == "Budget meeting prep"

    def test_filter_by_query_case_insensitive(self, service, mock_repository):
        """Test _filter_by_query is case-insensitive."""
        reminders = [
            self._make_reminder("IMPORTANT TASK"),
            self._make_reminder("important task"),
            self._make_reminder("Important Task"),
            self._make_reminder("unrelated"),
        ]

        filtered = service._filter_by_query(reminders, "important")

        assert len(filtered) == 3

    def test_search_without_completed_in_normal_mode(self, service, mock_repository):
        """Test that normal dashboard (no query) does not include completed in sections."""
        today = date.today()
        pending = self._make_reminder("Task", due_date=today)
        completed = self._make_reminder(
            "Done task",
            due_date=today,
            status=ReminderStatus.COMPLETED,
            completed_at=datetime.now(),
        )

        mock_repository.get_all.return_value = [pending, completed]

        result = service.get_dashboard_data()

        assert result["completed"] == []
        assert result["search_query"] is None
        assert result["total_results"] == 0
        assert pending in result["today"]
        # Completed should not appear in today
        assert completed not in result["today"]
