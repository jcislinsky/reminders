"""CSV-based implementation of ReminderRepository.

Critical Design Decisions:
1. Thread Safety: Use file-based locking (fcntl on Unix, msvcrt on Windows)
2. Data Integrity: Read entire file, modify in memory, write atomically
3. Error Handling: Graceful degradation if CSV is corrupted
4. Performance: For personal use (~100-1000 reminders), in-memory operations are sufficient
"""

import csv
import os
import platform
import time
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any, Generator
from uuid import UUID

import structlog

from reminders.exceptions import (
    CorruptedDataError,
    LockTimeoutError,
    ReminderNotFoundError,
    StorageError,
)
from reminders.models import Reminder, ReminderPriority, ReminderStatus
from reminders.repositories.base import ReminderRepository

logger: Any = structlog.get_logger(__name__)

# Platform-specific file locking
if platform.system() == "Windows":
    import msvcrt
else:
    import fcntl


class CSVReminderRepository(ReminderRepository):
    """CSV-based implementation of ReminderRepository.

    Thread-safety: Uses file locking for concurrent access.
    Atomic writes: Write to temp file, then rename (atomic on POSIX).
    """

    CSV_HEADERS = ["id", "content", "due_date", "priority", "status", "created_at", "completed_at"]
    LOCK_TIMEOUT = 5.0  # seconds
    LOCK_RETRY_INTERVAL = 0.1  # seconds

    def __init__(self, csv_path: Path):
        """Initialize CSV repository.

        Args:
            csv_path: Path to CSV file
        """
        self.csv_path = Path(csv_path)
        self._ensure_file_exists()

    def _ensure_file_exists(self) -> None:
        """Create CSV file with headers if it doesn't exist."""
        if not self.csv_path.exists():
            self.csv_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.csv_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=self.CSV_HEADERS)
                writer.writeheader()
            logger.info("csv_file_created", path=str(self.csv_path))

    @contextmanager
    def _lock_file(self, file_handle) -> Generator[None, None, None]:
        """Context manager for thread-safe file operations.

        Args:
            file_handle: Open file handle to lock

        Raises:
            LockTimeoutError: If lock cannot be acquired within timeout
        """
        start_time = time.time()
        locked = False

        try:
            while time.time() - start_time < self.LOCK_TIMEOUT:
                try:
                    if platform.system() == "Windows":
                        msvcrt.locking(file_handle.fileno(), msvcrt.LK_NBLCK, 1)  # type: ignore
                    else:
                        fcntl.flock(file_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    locked = True
                    logger.debug("file_locked", path=str(self.csv_path))
                    break
                except (IOError, OSError):
                    time.sleep(self.LOCK_RETRY_INTERVAL)

            if not locked:
                raise LockTimeoutError(f"Could not acquire lock on {self.csv_path} within {self.LOCK_TIMEOUT}s")

            yield

        finally:
            if locked:
                try:
                    if platform.system() == "Windows":
                        msvcrt.locking(file_handle.fileno(), msvcrt.LK_UNLCK, 1)  # type: ignore
                    else:
                        fcntl.flock(file_handle.fileno(), fcntl.LOCK_UN)
                    logger.debug("file_unlocked", path=str(self.csv_path))
                except (IOError, OSError) as e:
                    logger.warning("file_unlock_failed", path=str(self.csv_path), error=str(e))

    def _parse_reminder_row(self, row: dict) -> Reminder:
        """Parse CSV row into Reminder object.

        Args:
            row: Dictionary from CSV DictReader

        Returns:
            Reminder instance

        Raises:
            CorruptedDataError: If row cannot be parsed
        """
        try:
            # Handle completed_at with backward compatibility (may be missing or empty)
            completed_at_str = row.get("completed_at", "")
            completed_at = datetime.fromisoformat(completed_at_str) if completed_at_str else None

            # Handle priority with backward compatibility (may be missing in old CSV files)
            priority_str = row.get("priority", "")
            priority = ReminderPriority(priority_str) if priority_str else ReminderPriority.NORMAL

            return Reminder(
                id=UUID(row["id"]),
                content=row["content"],
                due_date=datetime.strptime(row["due_date"], "%Y-%m-%d").date(),
                status=ReminderStatus(row["status"]),
                created_at=datetime.fromisoformat(row["created_at"]),
                priority=priority,
                completed_at=completed_at,
            )
        except (KeyError, ValueError, TypeError) as e:
            logger.error("csv_row_parse_failed", row=row, error=str(e))
            raise CorruptedDataError(f"Failed to parse CSV row: {e}") from e

    def _reminder_to_row(self, reminder: Reminder) -> dict:
        """Convert Reminder to CSV row dictionary.

        Args:
            reminder: Reminder instance

        Returns:
            Dictionary suitable for CSV writing
        """
        return {
            "id": str(reminder.id),
            "content": reminder.content,
            "due_date": reminder.due_date.strftime("%Y-%m-%d"),
            "priority": reminder.priority.value,
            "status": reminder.status.value,
            "created_at": reminder.created_at.isoformat(),
            "completed_at": reminder.completed_at.isoformat() if reminder.completed_at else "",
        }

    def _read_all_reminders(self) -> list[Reminder]:
        """Read and parse all reminders from CSV.

        Returns:
            List of all reminders

        Raises:
            StorageError: If file cannot be read
            CorruptedDataError: If CSV is corrupted
        """
        try:
            with open(self.csv_path, "r", newline="", encoding="utf-8") as f:
                with self._lock_file(f):
                    reader = csv.DictReader(f)
                    reminders = []
                    for row in reader:
                        try:
                            reminders.append(self._parse_reminder_row(row))
                        except CorruptedDataError as e:
                            logger.warning("skipping_corrupted_row", row=row, error=str(e))
                            # Continue reading other rows
                    logger.debug("reminders_read", count=len(reminders))
                    return reminders
        except FileNotFoundError:
            logger.info("csv_file_not_found_creating", path=str(self.csv_path))
            self._ensure_file_exists()
            return []
        except Exception as e:
            logger.error("csv_read_failed", path=str(self.csv_path), error=str(e))
            raise StorageError(f"Failed to read CSV: {e}") from e

    def _write_all_reminders(self, reminders: list[Reminder]) -> None:
        """Write all reminders to CSV atomically.

        Args:
            reminders: List of reminders to write

        Raises:
            StorageError: If write operation fails
        """
        temp_path = self.csv_path.with_suffix(".tmp")
        try:
            # Write to temporary file
            with open(temp_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=self.CSV_HEADERS)
                writer.writeheader()
                for reminder in reminders:
                    writer.writerow(self._reminder_to_row(reminder))

            # Atomic rename (POSIX) or best-effort on Windows
            if platform.system() == "Windows":
                # Windows requires removing target first
                if self.csv_path.exists():
                    self.csv_path.unlink()
            os.rename(temp_path, self.csv_path)
            logger.debug("reminders_written", count=len(reminders))

        except Exception as e:
            logger.error("csv_write_failed", path=str(self.csv_path), error=str(e))
            if temp_path.exists():
                temp_path.unlink()
            raise StorageError(f"Failed to write CSV: {e}") from e

    def create(self, reminder: Reminder) -> Reminder:
        """Persist a new reminder."""
        reminders = self._read_all_reminders()
        reminders.append(reminder)
        self._write_all_reminders(reminders)
        logger.info("reminder_created", reminder_id=str(reminder.id), due_date=str(reminder.due_date))
        return reminder

    def get_by_id(self, reminder_id: UUID) -> Reminder | None:
        """Retrieve reminder by ID."""
        reminders = self._read_all_reminders()
        for reminder in reminders:
            if reminder.id == reminder_id:
                logger.debug("reminder_found", reminder_id=str(reminder_id))
                return reminder
        logger.debug("reminder_not_found", reminder_id=str(reminder_id))
        return None

    def get_all(self) -> list[Reminder]:
        """Retrieve all reminders."""
        return self._read_all_reminders()

    def get_due_by_date(self, due_date: date) -> list[Reminder]:
        """Retrieve all pending reminders due on or before given date."""
        reminders = self._read_all_reminders()
        due_reminders = [r for r in reminders if r.status == ReminderStatus.PENDING and r.due_date <= due_date]
        logger.debug("due_reminders_retrieved", count=len(due_reminders), due_date=str(due_date))
        return due_reminders

    def update(self, reminder: Reminder) -> Reminder:
        """Update existing reminder."""
        reminders = self._read_all_reminders()
        found = False
        for i, r in enumerate(reminders):
            if r.id == reminder.id:
                reminders[i] = reminder
                found = True
                break

        if not found:
            raise ReminderNotFoundError(f"Reminder {reminder.id} not found")

        self._write_all_reminders(reminders)
        logger.info("reminder_updated", reminder_id=str(reminder.id))
        return reminder

    def delete(self, reminder_id: UUID) -> bool:
        """Delete reminder by ID."""
        reminders = self._read_all_reminders()
        original_count = len(reminders)
        reminders = [r for r in reminders if r.id != reminder_id]

        if len(reminders) == original_count:
            logger.debug("reminder_not_found_for_deletion", reminder_id=str(reminder_id))
            return False

        self._write_all_reminders(reminders)
        logger.info("reminder_deleted", reminder_id=str(reminder_id))
        return True
