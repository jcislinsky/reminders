"""Business logic for reminder operations.

Why separate from repository?
- Business rules (snooze logic) don't belong in data layer
- Service can use multiple repositories if needed
- Clear separation improves testability
"""

from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import structlog

from reminders.config import Settings
from reminders.exceptions import InvalidDateError, ReminderNotFoundError
from reminders.models import Reminder, ReminderPriority, ReminderStatus, SnoozeStrategy
from reminders.repositories.base import ReminderRepository
from reminders.services import date_utils

logger: Any = structlog.get_logger(__name__)


class ReminderService:
    """Business logic for reminder operations."""

    def __init__(self, repository: ReminderRepository, settings: Settings):
        """Initialize reminder service.

        Args:
            repository: Repository for data access
            settings: Application settings
        """
        self.repository = repository
        self.settings = settings

    def create_reminder(
        self,
        content: str,
        due_date: date | None = None,
        priority: ReminderPriority | None = None,
    ) -> Reminder:
        """Create a new reminder with default due date and priority if not provided.

        Args:
            content: Reminder content
            due_date: Optional due date. If None, uses default strategy.
            priority: Optional priority level. If None, defaults to NORMAL.

        Returns:
            Created reminder

        Raises:
            StorageError: If creation fails
        """
        if due_date is None:
            # Use the configurable strategy from settings
            today = date.today()
            due_date = self._calculate_snooze_date(today, self.settings.default_creation_strategy, None)

        if priority is None:
            priority = ReminderPriority.NORMAL

        reminder = Reminder(
            id=uuid4(),
            content=content,
            due_date=due_date,
            status=ReminderStatus.PENDING,
            created_at=datetime.now(),
            priority=priority,
        )

        result = self.repository.create(reminder)
        logger.info(
            "reminder_created",
            reminder_id=str(result.id),
            due_date=str(result.due_date),
            priority=result.priority.value,
            has_content=len(result.content) > 0,
        )
        return result

    def complete_reminder(self, reminder_id: UUID) -> Reminder:
        """Mark reminder as completed.

        Args:
            reminder_id: UUID of the reminder

        Returns:
            Updated reminder

        Raises:
            ReminderNotFoundError: If reminder doesn't exist
            StorageError: If update fails
        """
        reminder = self.repository.get_by_id(reminder_id)
        if not reminder:
            raise ReminderNotFoundError(f"Reminder {reminder_id} not found")

        # Create new instance (immutable pattern)
        completed_at = datetime.now()
        updated = Reminder(
            id=reminder.id,
            content=reminder.content,
            due_date=reminder.due_date,
            status=ReminderStatus.COMPLETED,
            created_at=reminder.created_at,
            priority=reminder.priority,
            completed_at=completed_at,
        )

        result = self.repository.update(updated)
        logger.info(
            "reminder_completed",
            reminder_id=str(reminder_id),
            completed_at=completed_at.isoformat(),
            was_on_time=result.was_completed_on_time(),
        )
        return result

    def snooze_reminder(
        self, reminder_id: UUID, strategy: SnoozeStrategy, specific_date: date | None = None
    ) -> Reminder:
        """Reschedule reminder based on snooze strategy.

        Args:
            reminder_id: UUID of the reminder
            strategy: Snooze strategy to apply
            specific_date: Required if strategy is SPECIFIC_DATE

        Returns:
            Updated reminder

        Raises:
            ReminderNotFoundError: If reminder doesn't exist
            InvalidDateError: If specific_date is required but not provided
            StorageError: If update fails
        """
        reminder = self.repository.get_by_id(reminder_id)
        if not reminder:
            raise ReminderNotFoundError(f"Reminder {reminder_id} not found")

        # Calculate new due date based on strategy
        today = date.today()
        new_due_date = self._calculate_snooze_date(today, strategy, specific_date)

        updated = Reminder(
            id=reminder.id,
            content=reminder.content,
            due_date=new_due_date,
            status=reminder.status,
            created_at=reminder.created_at,
            priority=reminder.priority,
            completed_at=reminder.completed_at,
        )

        result = self.repository.update(updated)
        logger.info(
            "reminder_snoozed",
            reminder_id=str(reminder_id),
            old_due_date=str(reminder.due_date),
            new_due_date=str(new_due_date),
            strategy=strategy.value,
        )
        return result

    def update_reminder(
        self,
        reminder_id: UUID,
        content: str | None = None,
        priority: ReminderPriority | None = None,
    ) -> Reminder:
        """Update reminder content and/or priority.

        Args:
            reminder_id: UUID of the reminder
            content: New content text (optional, keeps existing if None)
            priority: New priority level (optional, keeps existing if None)

        Returns:
            Updated reminder

        Raises:
            ReminderNotFoundError: If reminder doesn't exist
            ValueError: If reminder is already completed
            StorageError: If update fails
        """
        reminder = self.repository.get_by_id(reminder_id)
        if not reminder:
            raise ReminderNotFoundError(f"Reminder {reminder_id} not found")

        if reminder.status == ReminderStatus.COMPLETED:
            raise ValueError("Cannot edit a completed reminder")

        # Create new instance with updated fields (immutable pattern)
        new_content = content if content is not None else reminder.content
        new_priority = priority if priority is not None else reminder.priority

        updated = Reminder(
            id=reminder.id,
            content=new_content,
            due_date=reminder.due_date,
            status=reminder.status,
            created_at=reminder.created_at,
            priority=new_priority,
            completed_at=reminder.completed_at,
        )

        result = self.repository.update(updated)
        logger.info(
            "reminder_updated",
            reminder_id=str(reminder_id),
            content_changed=content is not None,
            priority_changed=priority is not None,
            new_priority=new_priority.value if priority is not None else None,
        )
        return result

    def delete_reminder(self, reminder_id: UUID) -> bool:
        """Delete a reminder permanently.

        Args:
            reminder_id: UUID of the reminder to delete

        Returns:
            True if deleted successfully

        Raises:
            ReminderNotFoundError: If reminder doesn't exist
        """
        deleted = self.repository.delete(reminder_id)
        if not deleted:
            raise ReminderNotFoundError(f"Reminder {reminder_id} not found")

        logger.info("reminder_deleted", reminder_id=str(reminder_id))
        return True

    def _calculate_snooze_date(self, from_date: date, strategy: SnoozeStrategy, specific_date: date | None) -> date:
        """Calculate new due date based on snooze strategy.

        Args:
            from_date: Starting date for calculation
            strategy: Snooze strategy to apply
            specific_date: Required if strategy is SPECIFIC_DATE

        Returns:
            Calculated due date

        Raises:
            InvalidDateError: If specific_date is required but not provided
        """
        match strategy:
            case SnoozeStrategy.NEXT_WORKING_DAY:
                return date_utils.get_next_working_day(from_date)
            case SnoozeStrategy.EARLY_NEXT_WEEK:
                return date_utils.get_early_next_week(from_date)
            case SnoozeStrategy.MID_NEXT_WEEK:
                return date_utils.get_mid_next_week(from_date)
            case SnoozeStrategy.END_OF_NEXT_WEEK:
                return date_utils.get_end_of_next_week(from_date)
            case SnoozeStrategy.SPECIFIC_DATE:
                if not specific_date:
                    raise InvalidDateError("specific_date required for SPECIFIC_DATE strategy")
                return specific_date

    def get_dashboard_data(self, query: str | None = None) -> dict:
        """Get structured data for dashboard rendering, with optional search filtering.

        Args:
            query: Optional search string for case-insensitive substring match on content.
                   When provided, filters all reminders and includes completed matches.

        Returns:
            Dictionary with:
            - 'overdue': List of overdue reminders (sorted by priority: HIGH first)
            - 'today': List of reminders due today (sorted by priority: HIGH first)
            - 'calendar_view': List of 3 week dicts with priority counts per day (empty when searching)
            - 'this_week_by_day': Dict mapping day names to reminder lists for current week
            - 'upcoming_by_week': Dict mapping week labels to reminder lists (future weeks only)
            - 'completed': List of matching completed reminders (only when searching, sorted by completed_at desc)
            - 'search_query': The active search query string or None
            - 'total_results': Total count of matching reminders (0 when not searching)
        """
        all_reminders = self.repository.get_all()
        today = date.today()

        # Determine if we're searching (strip whitespace, treat empty as None)
        stripped_query = query.strip() if query else ""
        normalized_query = stripped_query if stripped_query else None
        is_searching = normalized_query is not None

        # Apply search filter if query is provided
        if is_searching and normalized_query:
            filtered_reminders = self._filter_by_query(all_reminders, normalized_query)
            logger.info(
                "search_performed",
                query=normalized_query,
                total_matches=len(filtered_reminders),
            )
        else:
            filtered_reminders = all_reminders

        # Separate pending and completed
        pending = [r for r in filtered_reminders if r.status == ReminderStatus.PENDING]
        completed = [r for r in filtered_reminders if r.status == ReminderStatus.COMPLETED] if is_searching else []

        # Sort completed by completed_at descending (most recent first)
        if completed:
            completed = sorted(completed, key=lambda r: r.completed_at or datetime.min, reverse=True)

        # Separate into overdue, today, and upcoming
        overdue = [r for r in pending if r.is_overdue(today)]
        due_today = [r for r in pending if r.is_due_today(today)]
        upcoming = [r for r in pending if r.due_date > today]

        # Sort each group by priority (HIGH first, then NORMAL, then LOW)
        overdue = self._sort_by_priority(overdue)
        due_today = self._sort_by_priority(due_today)

        # Split upcoming into this week (by day) and future weeks
        _, week_end = self._get_week_boundaries(today)
        this_week = [r for r in upcoming if r.due_date <= week_end]
        future_weeks = [r for r in upcoming if r.due_date > week_end]

        # Group this week by day, future by week
        this_week_by_day = self._group_by_day_this_week(this_week, today)
        upcoming_by_week = self._group_by_week(future_weeks)

        # Build calendar view only when not searching (calendar loses meaning with filtered results)
        if is_searching:
            calendar_view: list[dict[str, Any]] = []
        else:
            calendar_view = self._build_calendar_view(all_reminders, today)

        # Calculate total results for search
        total_results = len(filtered_reminders) if is_searching else 0

        logger.debug(
            "dashboard_data_retrieved",
            overdue_count=len(overdue),
            today_count=len(due_today),
            this_week_count=len(this_week),
            future_weeks_count=len(future_weeks),
            search_query=normalized_query,
            total_results=total_results,
        )

        return {
            "overdue": overdue,
            "today": due_today,
            "calendar_view": calendar_view,
            "this_week_by_day": this_week_by_day,
            "upcoming_by_week": upcoming_by_week,
            "completed": completed,
            "search_query": normalized_query,
            "total_results": total_results,
        }

    def _filter_by_query(self, reminders: list[Reminder], query: str) -> list[Reminder]:
        """Filter reminders by case-insensitive substring match on content.

        Args:
            reminders: List of reminders to filter
            query: Search string to match against reminder content

        Returns:
            Filtered list containing only reminders whose content contains the query
        """
        query_lower = query.lower()
        return [r for r in reminders if query_lower in r.content.lower()]

    def _sort_by_priority(self, reminders: list[Reminder]) -> list[Reminder]:
        """Sort reminders by priority (HIGH first, then NORMAL, then LOW).

        Args:
            reminders: List of reminders to sort

        Returns:
            Sorted list of reminders
        """
        priority_order = {
            ReminderPriority.HIGH: 0,
            ReminderPriority.NORMAL: 1,
            ReminderPriority.LOW: 2,
        }
        return sorted(reminders, key=lambda r: priority_order[r.priority])

    def _get_week_boundaries(self, reference_date: date) -> tuple[date, date]:
        """Get Monday and Sunday of the week containing reference_date.

        Args:
            reference_date: Any date within the target week

        Returns:
            Tuple of (monday, sunday) for the week
        """
        monday = reference_date - timedelta(days=reference_date.weekday())
        sunday = monday + timedelta(days=6)
        return monday, sunday

    def _group_by_day_this_week(self, reminders: list[Reminder], today: date) -> dict[str, list[Reminder]]:
        """Group reminders by day for the current week (tomorrow to Sunday).

        Args:
            reminders: List of reminders to group (should be filtered to this week)
            today: Reference date for determining current week

        Returns:
            Ordered dict with day names (e.g., "Tuesday", "Wednesday") as keys.
            Each day's reminders are sorted by priority.
        """
        # Day names for formatting
        day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

        # Group reminders by their weekday
        days: dict[int, list[Reminder]] = defaultdict(list)
        for reminder in reminders:
            weekday = reminder.due_date.weekday()
            days[weekday].append(reminder)

        # Build ordered result (only days that have reminders, in chronological order)
        result: dict[str, list[Reminder]] = {}
        for weekday in range(7):
            if weekday in days:
                day_name = day_names[weekday]
                result[day_name] = self._sort_by_priority(days[weekday])

        return result

    def _build_calendar_view(self, reminders: list[Reminder], today: date) -> list[dict[str, Any]]:
        """Build calendar view data for 3 weeks (current + next 2).

        Args:
            reminders: List of upcoming reminders
            today: Reference date for determining current week

        Returns:
            List of 3 week dicts with structure:
            [
                {
                    "week_label": "This Week",
                    "days": [
                        {
                            "day_name": "Mon",
                            "day_num": 2,
                            "date": date,
                            "is_past": bool,
                            "is_today": bool,
                            "priorities": {"HIGH": 1, "NORMAL": 2, "LOW": 0, "COMPLETED": 1}
                        },
                        ...
                    ]
                },
                ...
            ]
        """
        day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        week_labels = ["This Week", "Next Week", "Week After"]

        # Get the Monday of the current week
        monday_this_week, _ = self._get_week_boundaries(today)

        # Calculate end of 3-week period (Sunday of week 3)
        end_of_calendar = monday_this_week + timedelta(days=20)  # 3 weeks - 1 day = 20

        # Count reminders by day, priority, and status
        day_counts: dict[date, dict[str, int]] = defaultdict(lambda: {"HIGH": 0, "NORMAL": 0, "LOW": 0, "COMPLETED": 0})

        for reminder in reminders:
            reminder_date = reminder.due_date
            # Overdue pending reminders are aggregated into today's cell
            # so the calendar reflects total actionable items for today
            if reminder.status == ReminderStatus.PENDING and reminder_date < today:
                priority_key = reminder.priority.value
                day_counts[today][priority_key] += 1
            elif monday_this_week <= reminder_date <= end_of_calendar:
                if reminder.status == ReminderStatus.COMPLETED:
                    day_counts[reminder_date]["COMPLETED"] += 1
                else:
                    priority_key = reminder.priority.value
                    day_counts[reminder_date][priority_key] += 1

        # Build list of 3 weeks
        result: list[dict[str, Any]] = []
        current_monday = monday_this_week

        for week_idx in range(3):
            week_data: dict[str, Any] = {
                "week_label": week_labels[week_idx],
                "days": [],
            }

            for weekday in range(7):
                current_date = current_monday + timedelta(days=weekday)
                is_today = current_date == today
                is_past = current_date < today

                priorities = day_counts.get(current_date, {"HIGH": 0, "NORMAL": 0, "LOW": 0, "COMPLETED": 0})

                week_data["days"].append(
                    {
                        "day_name": day_names[weekday],
                        "day_num": current_date.day,
                        "date": current_date,
                        "is_past": is_past,
                        "is_today": is_today,
                        "priorities": priorities,
                    }
                )

            result.append(week_data)
            current_monday = current_monday + timedelta(days=7)

        return result

    def _group_by_week(self, reminders: list[Reminder]) -> dict[str, list[Reminder]]:
        """Group reminders by week and sort each group by priority.

        Args:
            reminders: List of reminders to group

        Returns:
            Dictionary mapping week labels to reminder lists (sorted by priority)
        """
        weeks = defaultdict(list)

        for reminder in reminders:
            # Calculate week label (e.g., "Week of Nov 25")
            week_start = reminder.due_date - timedelta(days=reminder.due_date.weekday())
            week_label = week_start.strftime("Week of %b %d")
            weeks[week_label].append(reminder)

        # Sort by week start date, and sort each week's reminders by priority
        sorted_weeks = dict(sorted(weeks.items(), key=lambda x: min(r.due_date for r in x[1])))
        # Sort reminders within each week by priority
        for week_label in sorted_weeks:
            sorted_weeks[week_label] = self._sort_by_priority(sorted_weeks[week_label])
        return sorted_weeks
