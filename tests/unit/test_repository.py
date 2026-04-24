"""Unit tests for CSV repository."""

from datetime import date, datetime
from uuid import uuid4

import pytest

from reminders.exceptions import ReminderNotFoundError
from reminders.models import Reminder, ReminderPriority, ReminderStatus
from reminders.repositories.csv_repository import CSVReminderRepository


class TestCSVReminderRepository:
    """Test suite for CSVReminderRepository."""

    def test_create_reminder(self, temp_csv_path):
        """Test creating a new reminder."""
        repo = CSVReminderRepository(temp_csv_path)
        reminder = Reminder(
            id=uuid4(),
            content="Test reminder",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
        )

        result = repo.create(reminder)
        assert result == reminder

        # Verify it was persisted
        retrieved = repo.get_by_id(reminder.id)
        assert retrieved is not None
        assert retrieved.id == reminder.id
        assert retrieved.content == reminder.content

    def test_get_by_id_existing(self, temp_csv_path):
        """Test retrieving an existing reminder by ID."""
        repo = CSVReminderRepository(temp_csv_path)
        reminder = Reminder(
            id=uuid4(),
            content="Test reminder",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
        )
        repo.create(reminder)

        result = repo.get_by_id(reminder.id)
        assert result is not None
        assert result.id == reminder.id

    def test_get_by_id_nonexistent(self, temp_csv_path):
        """Test retrieving a non-existent reminder returns None."""
        repo = CSVReminderRepository(temp_csv_path)
        result = repo.get_by_id(uuid4())
        assert result is None

    def test_get_all_empty(self, temp_csv_path):
        """Test get_all returns empty list when no reminders exist."""
        repo = CSVReminderRepository(temp_csv_path)
        result = repo.get_all()
        assert result == []

    def test_get_all_multiple(self, temp_csv_path):
        """Test get_all returns all reminders."""
        repo = CSVReminderRepository(temp_csv_path)
        reminder1 = Reminder(
            id=uuid4(),
            content="Reminder 1",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
        )
        reminder2 = Reminder(
            id=uuid4(),
            content="Reminder 2",
            due_date=date(2025, 11, 26),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 11, 0, 0),
        )
        repo.create(reminder1)
        repo.create(reminder2)

        result = repo.get_all()
        assert len(result) == 2
        assert reminder1 in result
        assert reminder2 in result

    def test_get_due_by_date(self, temp_csv_path):
        """Test retrieving reminders due by a specific date."""
        repo = CSVReminderRepository(temp_csv_path)

        # Create reminders with different due dates
        overdue = Reminder(
            id=uuid4(),
            content="Overdue",
            due_date=date(2025, 11, 20),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 20, 10, 0, 0),
        )
        due_today = Reminder(
            id=uuid4(),
            content="Due today",
            due_date=date(2025, 11, 21),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
        )
        future = Reminder(
            id=uuid4(),
            content="Future",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
        )
        completed = Reminder(
            id=uuid4(),
            content="Completed",
            due_date=date(2025, 11, 20),
            status=ReminderStatus.COMPLETED,
            created_at=datetime(2025, 11, 20, 10, 0, 0),
        )

        repo.create(overdue)
        repo.create(due_today)
        repo.create(future)
        repo.create(completed)

        # Get reminders due by today
        result = repo.get_due_by_date(date(2025, 11, 21))
        assert len(result) == 2
        assert overdue in result
        assert due_today in result
        assert future not in result
        assert completed not in result  # Completed should be excluded

    def test_update_existing_reminder(self, temp_csv_path):
        """Test updating an existing reminder."""
        repo = CSVReminderRepository(temp_csv_path)
        original = Reminder(
            id=uuid4(),
            content="Original content",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
        )
        repo.create(original)

        # Update the reminder
        updated = Reminder(
            id=original.id,
            content="Updated content",
            due_date=date(2025, 11, 26),
            status=ReminderStatus.COMPLETED,
            created_at=original.created_at,
        )
        result = repo.update(updated)
        assert result == updated

        # Verify the update was persisted
        retrieved = repo.get_by_id(original.id)
        assert retrieved is not None
        assert retrieved.content == "Updated content"
        assert retrieved.due_date == date(2025, 11, 26)
        assert retrieved.status == ReminderStatus.COMPLETED

    def test_update_nonexistent_reminder(self, temp_csv_path):
        """Test updating a non-existent reminder raises error."""
        repo = CSVReminderRepository(temp_csv_path)
        reminder = Reminder(
            id=uuid4(),
            content="Non-existent",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
        )

        with pytest.raises(ReminderNotFoundError):
            repo.update(reminder)

    def test_delete_existing_reminder(self, temp_csv_path):
        """Test deleting an existing reminder."""
        repo = CSVReminderRepository(temp_csv_path)
        reminder = Reminder(
            id=uuid4(),
            content="To be deleted",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
        )
        repo.create(reminder)

        result = repo.delete(reminder.id)
        assert result is True

        # Verify it was deleted
        retrieved = repo.get_by_id(reminder.id)
        assert retrieved is None

    def test_delete_nonexistent_reminder(self, temp_csv_path):
        """Test deleting a non-existent reminder returns False."""
        repo = CSVReminderRepository(temp_csv_path)
        result = repo.delete(uuid4())
        assert result is False

    def test_csv_file_created_on_init(self, temp_csv_path):
        """Test that CSV file is created with headers on initialization."""
        assert not temp_csv_path.exists()
        CSVReminderRepository(temp_csv_path)
        assert temp_csv_path.exists()

        # Verify headers
        with open(temp_csv_path, "r") as f:
            first_line = f.readline().strip()
            assert first_line == "id,content,due_date,priority,status,created_at,completed_at"

    def test_persistence_across_instances(self, temp_csv_path):
        """Test that data persists across repository instances."""
        # Create reminder with first instance
        repo1 = CSVReminderRepository(temp_csv_path)
        reminder = Reminder(
            id=uuid4(),
            content="Persistent reminder",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
        )
        repo1.create(reminder)

        # Retrieve with second instance
        repo2 = CSVReminderRepository(temp_csv_path)
        result = repo2.get_by_id(reminder.id)
        assert result is not None
        assert result.id == reminder.id
        assert result.content == reminder.content

    def test_completed_at_persistence(self, temp_csv_path):
        """Test that completed_at is properly persisted and retrieved."""
        repo = CSVReminderRepository(temp_csv_path)
        completed_at = datetime(2025, 11, 25, 14, 30, 0)
        reminder = Reminder(
            id=uuid4(),
            content="Completed reminder",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.COMPLETED,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
            completed_at=completed_at,
        )
        repo.create(reminder)

        # Retrieve and verify completed_at
        result = repo.get_by_id(reminder.id)
        assert result is not None
        assert result.completed_at == completed_at

    def test_completed_at_none_for_pending(self, temp_csv_path):
        """Test that completed_at is None for pending reminders."""
        repo = CSVReminderRepository(temp_csv_path)
        reminder = Reminder(
            id=uuid4(),
            content="Pending reminder",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
        )
        repo.create(reminder)

        # Retrieve and verify completed_at is None
        result = repo.get_by_id(reminder.id)
        assert result is not None
        assert result.completed_at is None

    def test_priority_persistence(self, temp_csv_path):
        """Test that priority is properly persisted and retrieved."""
        repo = CSVReminderRepository(temp_csv_path)
        reminder = Reminder(
            id=uuid4(),
            content="High priority reminder",
            due_date=date(2025, 11, 25),
            status=ReminderStatus.PENDING,
            created_at=datetime(2025, 11, 21, 10, 0, 0),
            priority=ReminderPriority.HIGH,
        )
        repo.create(reminder)

        # Retrieve and verify priority
        result = repo.get_by_id(reminder.id)
        assert result is not None
        assert result.priority == ReminderPriority.HIGH

    def test_priority_default_for_missing_column(self, temp_csv_path):
        """Test backward compatibility: missing priority defaults to NORMAL."""
        # Manually create a CSV file without priority column (old format)
        import csv

        temp_csv_path.parent.mkdir(parents=True, exist_ok=True)
        with open(temp_csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["id", "content", "due_date", "status", "created_at", "completed_at"])
            writer.writeheader()
            writer.writerow(
                {
                    "id": str(uuid4()),
                    "content": "Old format reminder",
                    "due_date": "2025-11-25",
                    "status": "PENDING",
                    "created_at": "2025-11-21T10:00:00",
                    "completed_at": "",
                }
            )

        # Read with new repository - should handle missing priority
        repo = CSVReminderRepository(temp_csv_path)
        reminders = repo.get_all()

        assert len(reminders) == 1
        assert reminders[0].priority == ReminderPriority.NORMAL

    def test_all_priority_levels_persistence(self, temp_csv_path):
        """Test that all priority levels are properly persisted."""
        repo = CSVReminderRepository(temp_csv_path)

        for priority in [ReminderPriority.LOW, ReminderPriority.NORMAL, ReminderPriority.HIGH]:
            reminder = Reminder(
                id=uuid4(),
                content=f"{priority.value} priority reminder",
                due_date=date(2025, 11, 25),
                status=ReminderStatus.PENDING,
                created_at=datetime(2025, 11, 21, 10, 0, 0),
                priority=priority,
            )
            repo.create(reminder)

            # Retrieve and verify
            result = repo.get_by_id(reminder.id)
            assert result is not None
            assert result.priority == priority
