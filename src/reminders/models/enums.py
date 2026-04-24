"""Enumerations for the reminders domain model."""

from enum import Enum


class ReminderStatus(str, Enum):
    """Status of a reminder.

    Why str, Enum? Allows direct string comparison and JSON serialization.
    """

    PENDING = "PENDING"
    COMPLETED = "COMPLETED"


class SnoozeStrategy(str, Enum):
    """Predefined strategies for rescheduling reminders."""

    NEXT_WORKING_DAY = "next_working_day"
    EARLY_NEXT_WEEK = "early_next_week"  # Monday
    MID_NEXT_WEEK = "mid_next_week"  # Wednesday
    END_OF_NEXT_WEEK = "end_of_next_week"  # Friday
    SPECIFIC_DATE = "specific_date"  # User-provided date


class ReminderPriority(str, Enum):
    """Priority level for reminders.

    Why str, Enum? Allows direct string comparison and JSON serialization.
    Used for sorting reminders within groups (HIGH first, then NORMAL, then LOW).
    """

    LOW = "LOW"
    NORMAL = "NORMAL"
    HIGH = "HIGH"
