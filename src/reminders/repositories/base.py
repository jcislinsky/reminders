"""Abstract repository interface for data access.

Why an abstract base class?
- Defines contract for data operations
- Enables dependency injection in services
- Makes testing trivial (mock the interface)
- Allows future storage backends (SQLite, PostgreSQL) without changing service layer
"""

from abc import ABC, abstractmethod
from datetime import date
from uuid import UUID

from reminders.models import Reminder


class ReminderRepository(ABC):
    """Abstract repository defining data access contract."""

    @abstractmethod
    def create(self, reminder: Reminder) -> Reminder:
        """Persist a new reminder.

        Args:
            reminder: Reminder instance to persist

        Returns:
            The persisted reminder

        Raises:
            StorageError: If the operation fails
        """
        pass

    @abstractmethod
    def get_by_id(self, reminder_id: UUID) -> Reminder | None:
        """Retrieve reminder by ID.

        Args:
            reminder_id: UUID of the reminder

        Returns:
            Reminder instance if found, None otherwise

        Raises:
            StorageError: If the operation fails
        """
        pass

    @abstractmethod
    def get_all(self) -> list[Reminder]:
        """Retrieve all reminders.

        Returns:
            List of all reminders (may be empty)

        Raises:
            StorageError: If the operation fails
        """
        pass

    @abstractmethod
    def get_due_by_date(self, due_date: date) -> list[Reminder]:
        """Retrieve all pending reminders due on or before given date.

        Args:
            due_date: Date to filter by

        Returns:
            List of pending reminders due on or before the date

        Raises:
            StorageError: If the operation fails
        """
        pass

    @abstractmethod
    def update(self, reminder: Reminder) -> Reminder:
        """Update existing reminder.

        Args:
            reminder: Reminder instance with updated data

        Returns:
            The updated reminder

        Raises:
            ReminderNotFoundError: If reminder doesn't exist
            StorageError: If the operation fails
        """
        pass

    @abstractmethod
    def delete(self, reminder_id: UUID) -> bool:
        """Delete reminder by ID.

        Args:
            reminder_id: UUID of the reminder to delete

        Returns:
            True if deleted, False if not found

        Raises:
            StorageError: If the operation fails
        """
        pass
