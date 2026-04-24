"""Unit tests for domain models."""

from dataclasses import FrozenInstanceError
from datetime import date, datetime
from uuid import uuid4

import pytest

from reminders.models import Reminder, ReminderPriority, ReminderStatus


class TestReminder:
    """Test suite for Reminder model."""

    def test_is_overdue_with_past_date(self):
        """Test that a pending reminder with past due date is overdue."""
        reminder = Reminder(
            id=uuid4(),
            content="Test",
            due_date=date(2025, 11, 1),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 1, 9, 0, 0),
        )
        reference = date(2025, 11, 21)
        assert reminder.is_overdue(reference) is True

    def test_is_overdue_with_today(self):
        """Test that a reminder due today is not overdue."""
        reminder = Reminder(
            id=uuid4(),
            content="Test",
            due_date=date(2025, 11, 21),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 9, 0, 0),
        )
        reference = date(2025, 11, 21)
        assert reminder.is_overdue(reference) is False

    def test_is_overdue_with_future_date(self):
        """Test that a reminder due in the future is not overdue."""
        reminder = Reminder(
            id=uuid4(),
            content="Test",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 9, 0, 0),
        )
        reference = date(2025, 11, 21)
        assert reminder.is_overdue(reference) is False

    def test_is_overdue_completed_reminder(self):
        """Test that completed reminders are never overdue."""
        reminder = Reminder(
            id=uuid4(),
            content="Test",
            due_date=date(2025, 11, 1),
            status=ReminderStatus.COMPLETED,
            created_at=datetime(2025, 11, 1, 9, 0, 0),
        )
        reference = date(2025, 11, 21)
        assert reminder.is_overdue(reference) is False

    def test_is_due_today_with_matching_date(self):
        """Test that a reminder with matching due date is due today."""
        reminder = Reminder(
            id=uuid4(),
            content="Test",
            due_date=date(2025, 11, 21),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 9, 0, 0),
        )
        reference = date(2025, 11, 21)
        assert reminder.is_due_today(reference) is True

    def test_is_due_today_with_past_date(self):
        """Test that an overdue reminder is not due today."""
        reminder = Reminder(
            id=uuid4(),
            content="Test",
            due_date=date(2025, 11, 1),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 1, 9, 0, 0),
        )
        reference = date(2025, 11, 21)
        assert reminder.is_due_today(reference) is False

    def test_is_due_today_with_future_date(self):
        """Test that a future reminder is not due today."""
        reminder = Reminder(
            id=uuid4(),
            content="Test",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 9, 0, 0),
        )
        reference = date(2025, 11, 21)
        assert reminder.is_due_today(reference) is False

    def test_is_actionable_with_past_date(self):
        """Test that overdue reminders are actionable."""
        reminder = Reminder(
            id=uuid4(),
            content="Test",
            due_date=date(2025, 11, 1),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 1, 9, 0, 0),
        )
        reference = date(2025, 11, 21)
        assert reminder.is_actionable(reference) is True

    def test_is_actionable_with_today(self):
        """Test that reminders due today are actionable."""
        reminder = Reminder(
            id=uuid4(),
            content="Test",
            due_date=date(2025, 11, 21),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 9, 0, 0),
        )
        reference = date(2025, 11, 21)
        assert reminder.is_actionable(reference) is True

    def test_is_actionable_with_future_date(self):
        """Test that future reminders are not actionable."""
        reminder = Reminder(
            id=uuid4(),
            content="Test",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 9, 0, 0),
        )
        reference = date(2025, 11, 21)
        assert reminder.is_actionable(reference) is False

    def test_is_actionable_completed_reminder(self):
        """Test that completed reminders are not actionable."""
        reminder = Reminder(
            id=uuid4(),
            content="Test",
            due_date=date(2025, 11, 21),
            status=ReminderStatus.COMPLETED,
            created_at=datetime(2025, 11, 21, 9, 0, 0),
        )
        reference = date(2025, 11, 21)
        assert reminder.is_actionable(reference) is False

    def test_reminder_immutability(self):
        """Test that Reminder instances are immutable."""
        reminder = Reminder(
            id=uuid4(),
            content="Test",
            due_date=date(2025, 11, 21),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 9, 0, 0),
        )
        with pytest.raises(FrozenInstanceError):
            setattr(reminder, "content", "Modified")

    def test_was_completed_on_time_not_completed(self):
        """Test that pending reminder returns None for on-time check."""
        reminder = Reminder(
            id=uuid4(),
            content="Test",
            due_date=date(2025, 11, 21),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 20, 10, 0, 0),
        )
        assert reminder.was_completed_on_time() is None

    def test_was_completed_on_time_completed_before_due(self):
        """Test reminder completed before due date returns True."""
        reminder = Reminder(
            id=uuid4(),
            content="Test",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.COMPLETED,
            created_at=datetime(2025, 11, 20, 10, 0, 0),
            completed_at=datetime(2025, 11, 24, 14, 30, 0),  # Day before due
        )
        assert reminder.was_completed_on_time() is True

    def test_was_completed_on_time_completed_on_due(self):
        """Test reminder completed on due date returns True."""
        reminder = Reminder(
            id=uuid4(),
            content="Test",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.COMPLETED,
            created_at=datetime(2025, 11, 20, 10, 0, 0),
            completed_at=datetime(2025, 11, 25, 23, 59, 59),  # Same day as due
        )
        assert reminder.was_completed_on_time() is True

    def test_was_completed_on_time_completed_after_due(self):
        """Test reminder completed after due date returns False."""
        reminder = Reminder(
            id=uuid4(),
            content="Test",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.COMPLETED,
            created_at=datetime(2025, 11, 20, 10, 0, 0),
            completed_at=datetime(2025, 11, 26, 10, 0, 0),  # Day after due
        )
        assert reminder.was_completed_on_time() is False


class TestReminderPriority:
    """Test suite for Reminder priority field."""

    def test_default_priority_is_normal(self):
        """Test that priority defaults to NORMAL."""
        reminder = Reminder(
            id=uuid4(),
            content="Test",
            due_date=date(2025, 11, 21),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
        )
        assert reminder.priority == ReminderPriority.NORMAL

    def test_explicit_high_priority(self):
        """Test creating a reminder with HIGH priority."""
        reminder = Reminder(
            id=uuid4(),
            content="Urgent task",
            due_date=date(2025, 11, 21),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
            priority=ReminderPriority.HIGH,
        )
        assert reminder.priority == ReminderPriority.HIGH

    def test_explicit_low_priority(self):
        """Test creating a reminder with LOW priority."""
        reminder = Reminder(
            id=uuid4(),
            content="Low priority task",
            due_date=date(2025, 11, 21),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
            priority=ReminderPriority.LOW,
        )
        assert reminder.priority == ReminderPriority.LOW

    def test_priority_enum_values(self):
        """Test that priority enum has correct string values."""
        assert ReminderPriority.LOW.value == "LOW"
        assert ReminderPriority.NORMAL.value == "NORMAL"
        assert ReminderPriority.HIGH.value == "HIGH"
