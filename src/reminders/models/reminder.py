"""Domain model for reminders."""

from dataclasses import dataclass, field
from datetime import date, datetime
from uuid import UUID

from .enums import ReminderPriority, ReminderStatus


@dataclass(frozen=True)
class Reminder:
    """Domain model representing a follow-up reminder.

    Why dataclass?
    - Immutable by default (with frozen=True)
    - Auto-generates __init__, __repr__, __eq__
    - Type hints improve IDE support and mypy validation
    """

    id: UUID
    content: str
    due_date: date
    status: ReminderStatus
    created_at: datetime
    priority: ReminderPriority = field(default=ReminderPriority.NORMAL)
    completed_at: datetime | None = None  # Set when status changes to COMPLETED

    def is_overdue(self, reference_date: date | None = None) -> bool:
        """Check if reminder is overdue relative to reference date.

        Args:
            reference_date: Date to compare against. Defaults to today.

        Returns:
            True if the reminder is overdue and still pending.
        """
        ref = reference_date or date.today()
        return self.due_date < ref and self.status == ReminderStatus.PENDING

    def is_due_today(self, reference_date: date | None = None) -> bool:
        """Check if reminder is due today.

        Args:
            reference_date: Date to compare against. Defaults to today.

        Returns:
            True if the reminder is due today and still pending.
        """
        ref = reference_date or date.today()
        return self.due_date == ref and self.status == ReminderStatus.PENDING

    def is_actionable(self, reference_date: date | None = None) -> bool:
        """Check if reminder should appear in actionable list.

        Args:
            reference_date: Date to compare against. Defaults to today.

        Returns:
            True if the reminder is due today or overdue and still pending.
        """
        ref = reference_date or date.today()
        return self.due_date <= ref and self.status == ReminderStatus.PENDING

    def was_completed_on_time(self) -> bool | None:
        """Check if reminder was completed on or before the due date.

        Returns:
            True if completed on or before due_date.
            False if completed after due_date.
            None if not yet completed.
        """
        if self.completed_at is None:
            return None
        return self.completed_at.date() <= self.due_date
