"""Date calculation utilities for snooze strategies.

All functions are pure with no side effects, making them easily testable.
"""

from datetime import date, timedelta


def get_next_working_day(from_date: date) -> date:
    """Calculate next working day (skip weekends).

    Logic:
    - Friday (4) -> Monday (+3 days)
    - Saturday (5) -> Monday (+2 days)
    - Other days (including Sunday) -> Next day (+1 day)

    Args:
        from_date: Starting date

    Returns:
        Next working day (Monday-Friday)
    """
    weekday = from_date.weekday()
    if weekday == 4:  # Friday
        return from_date + timedelta(days=3)
    elif weekday == 5:  # Saturday
        return from_date + timedelta(days=2)
    else:
        return from_date + timedelta(days=1)


def get_next_weekday(from_date: date, target_weekday: int) -> date:
    """Get the next occurrence of target_weekday (0=Monday, 6=Sunday).

    Returns the coming week's target_weekday, not the current week.

    Args:
        from_date: Starting date
        target_weekday: Target day of week (0=Monday, 6=Sunday)

    Returns:
        Next occurrence of the target weekday
    """
    days_ahead = target_weekday - from_date.weekday()
    if days_ahead <= 0:  # Target day already passed this week
        days_ahead += 7
    return from_date + timedelta(days=days_ahead)


def get_early_next_week(from_date: date) -> date:
    """Get coming Monday.

    Args:
        from_date: Starting date

    Returns:
        Next Monday
    """
    return get_next_weekday(from_date, 0)  # Monday = 0


def get_mid_next_week(from_date: date) -> date:
    """Get coming Wednesday.

    Args:
        from_date: Starting date

    Returns:
        Next Wednesday
    """
    return get_next_weekday(from_date, 2)  # Wednesday = 2


def get_end_of_next_week(from_date: date) -> date:
    """Get coming Friday.

    Args:
        from_date: Starting date

    Returns:
        Next Friday
    """
    return get_next_weekday(from_date, 4)  # Friday = 4
