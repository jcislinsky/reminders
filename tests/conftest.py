"""Pytest configuration and shared fixtures."""

from datetime import date, datetime
from uuid import uuid4

import pytest

from reminders.models import Reminder, ReminderStatus


@pytest.fixture
def sample_reminder():
    """Provide a sample reminder for testing."""
    return Reminder(
        id=uuid4(),
        content="Test reminder",
        due_date=date.today(),
        status=ReminderStatus.PENDING,
        created_at=datetime.now(),
    )


@pytest.fixture
def overdue_reminder():
    """Provide an overdue reminder for testing."""
    return Reminder(
        id=uuid4(),
        content="Overdue reminder",
        due_date=date(2025, 11, 1),
        status=ReminderStatus.PENDING,
        created_at=datetime(2025, 11, 1, 10, 0, 0),
    )


@pytest.fixture
def completed_reminder():
    """Provide a completed reminder for testing."""
    return Reminder(
        id=uuid4(),
        content="Completed reminder",
        due_date=date.today(),
        status=ReminderStatus.COMPLETED,
        created_at=datetime.now(),
        completed_at=datetime.now(),
    )


@pytest.fixture
def temp_csv_path(tmp_path):
    """Provide a temporary CSV file path for testing."""
    return tmp_path / "test_reminders.csv"
