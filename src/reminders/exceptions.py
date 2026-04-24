"""Custom exceptions for the reminders application."""


class ReminderError(Exception):
    """Base exception for reminder-related errors."""

    pass


class ReminderNotFoundError(ReminderError):
    """Raised when reminder ID doesn't exist."""

    pass


class InvalidDateError(ReminderError):
    """Raised for invalid date operations."""

    pass


class StorageError(ReminderError):
    """Base for storage-related errors."""

    pass


class CorruptedDataError(StorageError):
    """Raised when CSV data cannot be parsed."""

    pass


class LockTimeoutError(StorageError):
    """Raised when file lock cannot be acquired."""

    pass
