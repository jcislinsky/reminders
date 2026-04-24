# Technical Design Document: Reminders Application

## 1. Overview

This document provides the technical architecture, design decisions, and implementation blueprint for the Reminders application as specified in `SPEC.md`. The design prioritizes simplicity, testability, and maintainability following established engineering principles.

## 2. System Architecture

### 2.1 Architecture Pattern

The application follows a **layered architecture** with clear separation of concerns:

```
┌─────────────────────────────────────────────────────────┐
│                   Presentation Layer                    │
│            (FastAPI Routes + Jinja2 Templates)          │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│                   Service Layer                         │
│        (Business Logic, Date Calculations, Rules)       │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│                  Repository Layer                       │
│           (Data Access Abstraction with CSV)            │
└────────────────────┬────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────┐
│                  Storage Layer                          │
│                  (reminders.csv)                        │
└─────────────────────────────────────────────────────────┘
```

**Why this architecture?**
- **Testability**: Each layer can be tested independently with mocks
- **Maintainability**: Clear boundaries make code changes localized
- **Flexibility**: Easy to swap CSV storage for SQLite/database later
- **Simplicity**: Not over-engineered for the application's scope

### 2.2 Project Structure

```
reminders/
├── src/
│   ├── reminders/
│   │   ├── __init__.py
│   │   ├── main.py                    # FastAPI app initialization
│   │   ├── config.py                  # Configuration management
│   │   │
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── reminder.py            # Reminder domain model
│   │   │   └── enums.py               # Status, SnoozeStrategy enums
│   │   │
│   │   ├── repositories/
│   │   │   ├── __init__.py
│   │   │   ├── base.py                # Abstract repository interface
│   │   │   └── csv_repository.py      # CSV implementation
│   │   │
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── reminder_service.py    # Core business logic
│   │   │   └── date_utils.py          # Date calculation utilities
│   │   │
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── routes.py              # FastAPI route handlers
│   │   │   └── schemas.py             # Pydantic request/response models
│   │   │
│   │   ├── templates/
│   │   │   ├── base.html              # Base template
│   │   │   ├── dashboard.html         # Main dashboard view
│   │   │   └── components/
│   │   │       ├── reminder_item.html # Reusable reminder card
│   │   │       └── snooze_buttons.html
│   │   │
│   │   └── static/
│   │       ├── css/
│   │       │   └── style.css
│   │       └── js/
│   │           └── app.js             # Minimal client-side interactions
│   │
├── tests/
│   ├── __init__.py
│   ├── conftest.py                    # Pytest fixtures
│   ├── unit/
│   │   ├── test_models.py
│   │   ├── test_repository.py
│   │   ├── test_service.py
│   │   └── test_date_utils.py
│   ├── integration/
│   │   └── test_api.py
│   └── test_data/
│       └── sample_reminders.csv
│
├── scripts/
│   └── run-quality-checks.sh
├── data/                              # Runtime data directory
│   └── reminders.csv                  # Created at runtime
├── pyproject.toml
├── SPEC.md
└── TECHNICAL_DESIGN.md
```

**Why this structure?**
- Follows Python package best practices
- Clear separation by responsibility (models, services, repositories)
- Test structure mirrors source structure for easy navigation
- Static files separated from templates for caching strategies

## 3. Detailed Component Design

### 3.1 Models Layer (`models/`)

#### 3.1.1 Reminder Model

```python
from dataclasses import dataclass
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
    priority: ReminderPriority = ReminderPriority.NORMAL  # Default to NORMAL priority
    completed_at: datetime | None = None  # Set when status changes to COMPLETED
    
    def is_overdue(self, reference_date: date | None = None) -> bool:
        """Check if reminder is overdue relative to reference date."""
        ref = reference_date or date.today()
        return self.due_date < ref and self.status == ReminderStatus.PENDING
    
    def is_due_today(self, reference_date: date | None = None) -> bool:
        """Check if reminder is due today."""
        ref = reference_date or date.today()
        return self.due_date == ref and self.status == ReminderStatus.PENDING
    
    def is_actionable(self, reference_date: date | None = None) -> bool:
        """Check if reminder should appear in actionable list."""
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
```

**Design Notes:**
- `reference_date` parameter allows testing without mocking `date.today()`
- Business rules encapsulated in the model (Single Responsibility)
- Methods are pure functions (no side effects)
- `completed_at` enables tracking completion timeliness for evaluation

#### 3.1.2 Enums

```python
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
    EARLY_NEXT_WEEK = "early_next_week"      # Monday
    MID_NEXT_WEEK = "mid_next_week"          # Wednesday
    END_OF_NEXT_WEEK = "end_of_next_week"    # Friday
    SPECIFIC_DATE = "specific_date"          # User-provided date

class ReminderPriority(str, Enum):
    """Priority level for reminders.
    
    Why str, Enum? Allows direct string comparison and JSON serialization.
    Used for sorting reminders within groups (HIGH first, then NORMAL, then LOW).
    """
    LOW = "LOW"
    NORMAL = "NORMAL"
    HIGH = "HIGH"
```

### 3.2 Repository Layer (`repositories/`)

#### 3.2.1 Abstract Repository Interface

**Why an abstract base class?**
- Defines contract for data operations
- Enables dependency injection in services
- Makes testing trivial (mock the interface)
- Allows future storage backends (SQLite, PostgreSQL) without changing service layer

```python
from abc import ABC, abstractmethod
from uuid import UUID
from datetime import date
from ..models.reminder import Reminder

class ReminderRepository(ABC):
    """Abstract repository defining data access contract."""
    
    @abstractmethod
    def create(self, reminder: Reminder) -> Reminder:
        """Persist a new reminder."""
        pass
    
    @abstractmethod
    def get_by_id(self, reminder_id: UUID) -> Reminder | None:
        """Retrieve reminder by ID."""
        pass
    
    @abstractmethod
    def get_all(self) -> list[Reminder]:
        """Retrieve all reminders."""
        pass
    
    @abstractmethod
    def get_due_by_date(self, due_date: date) -> list[Reminder]:
        """Retrieve all pending reminders due on or before given date."""
        pass
    
    @abstractmethod
    def update(self, reminder: Reminder) -> Reminder:
        """Update existing reminder."""
        pass
    
    @abstractmethod
    def delete(self, reminder_id: UUID) -> bool:
        """Delete reminder by ID."""
        pass
```

#### 3.2.2 CSV Repository Implementation

**Critical Design Decisions:**

1. **Thread Safety**: Use file-based locking (`fcntl` on Unix, `msvcrt` on Windows)
2. **Data Integrity**: Read entire file, modify in memory, write atomically
3. **Error Handling**: Graceful degradation if CSV is corrupted
4. **Performance**: For personal use (~100-1000 reminders), in-memory operations are sufficient

```python
import csv
import fcntl  # Unix file locking
from pathlib import Path
from typing import List
from uuid import UUID
from datetime import datetime, date
from contextlib import contextmanager

class CSVReminderRepository(ReminderRepository):
    """CSV-based implementation of ReminderRepository.
    
    Thread-safety: Uses file locking for concurrent access.
    Atomic writes: Write to temp file, then rename (atomic on POSIX).
    """
    
    def __init__(self, csv_path: Path):
        self.csv_path = csv_path
        self._ensure_file_exists()
    
    @contextmanager
    def _lock_file(self, mode: str):
        """Context manager for thread-safe file operations."""
        # Implementation details...
        pass
    
    def _read_all_reminders(self) -> list[Reminder]:
        """Read and parse all reminders from CSV."""
        # Parse CSV rows into Reminder objects
        # Handle parsing errors gracefully
        pass
    
    def _write_all_reminders(self, reminders: list[Reminder]) -> None:
        """Write all reminders to CSV atomically."""
        # Write to temporary file
        # Atomic rename to actual file
        pass
```

**Why this approach?**
- Simple: Entire file fits in memory for personal use
- Safe: File locking prevents corruption
- Atomic: Rename operation is atomic on POSIX systems
- Testable: Easy to test with temporary files

### 3.3 Service Layer (`services/`)

#### 3.3.1 Date Utilities

Pure functions for date calculations, making them easily testable.

#### 3.3.2 Text Utilities

Pure functions for text processing, including checkbox formatting, URL detection, linkification, and display label generation.

##### Checkbox Formatting

The `format_text_content()` function converts markdown-style checkbox syntax to unicode symbols for visual display:

| Syntax | Unicode | Character |
|--------|---------|-----------|
| `[ ]` | U+2610 | ☐ (empty checkbox) |
| `[x]` or `[X]` | U+2611 | ☑ (checked checkbox) |

**Pattern matching rules:**
- Checkbox patterns must be at start of line OR preceded by whitespace
- This prevents false positives like `array[0]` or `word[ ]`
- Pattern: `(^|(?<=\n)|(?<=\s))\[ \](?=\s|$)` for empty checkboxes

**Why checkbox formatting?**
- Task lists in reminders (e.g., "Open CZ position") benefit from visual checkbox symbols
- Unicode symbols render consistently across browsers
- No interactive state management needed (display-only)

```python
def format_text_content(text: str) -> str:
    """Format text content with checkbox conversion.
    
    Converts:
    - [ ] → ☐ (empty checkbox)
    - [x] or [X] → ☑ (checked checkbox)
    
    Args:
        text: Raw text content
        
    Returns:
        Formatted text with checkboxes converted to unicode
    """
    # Implementation uses regex patterns with lookbehind assertions
    pass
```

##### URL Display Labels

Long URLs are converted to user-friendly display labels while preserving the full URL in the href attribute. The `get_url_display_label()` function identifies URL types and extracts meaningful labels:

| URL Type | Pattern | Display Label Example |
|----------|---------|----------------------|
| Jira/Atlassian Issue | `atlassian.net/browse/{KEY}` | `TECH-800` |
| Confluence Page | `atlassian.net/wiki/spaces/{SPACE}/pages/{ID}/{TITLE}` | `CE: Page Title` |
| MS Teams Message | `teams.microsoft.com/l/message/...?teamName=X&channelName=Y` | `Teams: Team Name / Channel` |
| MS Teams Chat | `teams.microsoft.com/l/message/...` (no team params) | `Teams Message` |
| ServiceNow Ticket | `service-now.com/sp?id=ticket` | `ServiceNow Ticket` |
| Generic URL | Any other URL | `domain.com/path...` (truncated) |

**Why URL label extraction?**
- Long URLs (especially MS Teams, 300+ chars) clutter the UI
- Meaningful labels improve scannability and user experience
- Full URL remains accessible via tooltip and click

```python
import re
from html import escape
from urllib.parse import urlparse, parse_qs, unquote

def get_url_display_label(url: str, max_length: int = 50) -> str:
    """Generate a user-friendly display label for a URL.
    
    Identifies known URL patterns (Jira, Teams, Confluence, ServiceNow)
    and extracts meaningful labels. Falls back to truncated domain/path
    for unknown URLs.
    
    Args:
        url: The URL to generate a label for
        max_length: Maximum length for generic URL truncation
        
    Returns:
        A shortened, human-readable label for the URL
    """
    # Implementation handles each URL type with specific extraction logic
    pass

def linkify_urls(text: str) -> str:
    """Convert URLs in text to clickable HTML anchor tags with friendly labels.
    
    Why this approach?
    - Detects http://, https://, and www. prefixed URLs
    - Generates user-friendly display labels for known URL types
    - Adds title attribute with full URL for tooltip on hover
    - Adds security attributes (target="_blank", rel="noopener noreferrer")
    - Escapes HTML in non-URL portions to prevent XSS
    
    Args:
        text: Input text that may contain URLs
        
    Returns:
        HTML string with URLs converted to anchor tags with display labels
        
    Security Considerations:
    - target="_blank": Opens links in new tab for better UX
    - rel="noopener noreferrer": Prevents window.opener access and referrer leaking
    - HTML escaping: Protects against XSS in non-URL content
    - title attribute: Shows full URL on hover for transparency
    """
    url_pattern = r'(https?://[^\s)]+|www\.[^\s)]+)'
    
    def replace_url(match):
        url = match.group(0)
        href = url if url.startswith('http') else f'http://{url}'
        display_label = get_url_display_label(url)
        escaped_href = escape(href, quote=True)
        escaped_label = escape(display_label)
        return f'<a href="{escaped_href}" title="{escaped_href}" target="_blank" rel="noopener noreferrer">{escaped_label}</a>'
    
    escaped_text = escape(text)
    return re.sub(url_pattern, replace_url, escaped_text)
```

**Why separate utility module?**
- Pure functions are trivially testable
- Reusable across different templates and contexts
- Easy to verify correctness with comprehensive test cases
- Keeps template logic minimal

```python
from datetime import date, timedelta

def get_next_working_day(from_date: date) -> date:
    """Calculate next working day (skip weekends).
    
    Logic:
    - Friday (4) -> Monday (+3 days)
    - Saturday (5) -> Monday (+2 days)
    - Other days (including Sunday) -> Next day (+1 day)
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
    """
    days_ahead = target_weekday - from_date.weekday()
    if days_ahead <= 0:  # Target day already passed this week
        days_ahead += 7
    return from_date + timedelta(days=days_ahead)

def get_early_next_week(from_date: date) -> date:
    """Get coming Monday."""
    return get_next_weekday(from_date, 0)  # Monday = 0

def get_mid_next_week(from_date: date) -> date:
    """Get coming Wednesday."""
    return get_next_weekday(from_date, 2)  # Wednesday = 2

def get_end_of_next_week(from_date: date) -> date:
    """Get coming Friday."""
    return get_next_weekday(from_date, 4)  # Friday = 4
```

**Why separate utility module?**
- Pure functions are trivially testable
- Reusable across different services
- Easy to verify correctness with table-driven tests

#### 3.3.3 Reminder Service

Orchestrates business logic using repository and utilities.

```python
from uuid import uuid4
from datetime import date, datetime
from ..models.reminder import Reminder, ReminderStatus, SnoozeStrategy
from ..repositories.base import ReminderRepository
from . import date_utils
from ..config import Settings

class ReminderService:
    """Business logic for reminder operations.
    
    Why separate from repository?
    - Business rules (snooze logic) don't belong in data layer
    - Service can use multiple repositories if needed
    - Clear separation improves testability
    """
    
    def __init__(self, repository: ReminderRepository, settings: Settings):
        self.repository = repository
        self.settings = settings
    
    def create_reminder(self, content: str, due_date: date | None = None) -> Reminder:
        """Create a new reminder with default due date if not provided."""
        if due_date is None:
            # Use the configurable strategy from settings
            today = date.today()
            due_date = self._calculate_snooze_date(
                today, self.settings.default_creation_strategy, None
            )
        
        reminder = Reminder(
            id=uuid4(),
            content=content,
            due_date=due_date,
            status=ReminderStatus.PENDING,
            created_at=datetime.now()
        )
        return self.repository.create(reminder)
    
    def complete_reminder(self, reminder_id: UUID) -> Reminder:
        """Mark reminder as completed."""
        reminder = self.repository.get_by_id(reminder_id)
        if not reminder:
            raise ValueError(f"Reminder {reminder_id} not found")
        
        # Create new instance (immutable pattern)
        updated = Reminder(
            id=reminder.id,
            content=reminder.content,
            due_date=reminder.due_date,
            status=ReminderStatus.COMPLETED,
            created_at=reminder.created_at
        )
        return self.repository.update(updated)
    
    def snooze_reminder(
        self,
        reminder_id: UUID,
        strategy: SnoozeStrategy,
        specific_date: date | None = None
    ) -> Reminder:
        """Reschedule reminder based on snooze strategy."""
        reminder = self.repository.get_by_id(reminder_id)
        if not reminder:
            raise ValueError(f"Reminder {reminder_id} not found")
        
        # Calculate new due date based on strategy
        today = date.today()
        new_due_date = self._calculate_snooze_date(today, strategy, specific_date)
        
        updated = Reminder(
            id=reminder.id,
            content=reminder.content,
            due_date=new_due_date,
            status=reminder.status,
            created_at=reminder.created_at
        )
        return self.repository.update(updated)
    
    def update_reminder(
        self,
        reminder_id: UUID,
        content: str | None = None,
        priority: ReminderPriority | None = None
    ) -> Reminder:
        """Update reminder content and/or priority.
        
        Args:
            reminder_id: The ID of the reminder to update.
            content: New content text (optional, keeps existing if None).
            priority: New priority level (optional, keeps existing if None).
            
        Returns:
            Updated Reminder object.
            
        Raises:
            ValueError: If reminder not found or already completed.
        """
        reminder = self.repository.get_by_id(reminder_id)
        if not reminder:
            raise ValueError(f"Reminder {reminder_id} not found")
        
        if reminder.status == ReminderStatus.COMPLETED:
            raise ValueError("Cannot edit a completed reminder")
        
        # Create new instance with updated fields (immutable pattern)
        updated = Reminder(
            id=reminder.id,
            content=content if content is not None else reminder.content,
            due_date=reminder.due_date,
            status=reminder.status,
            created_at=reminder.created_at,
            priority=priority if priority is not None else reminder.priority,
            completed_at=reminder.completed_at
        )
        return self.repository.update(updated)
    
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
        return True
    
    def _calculate_snooze_date(
        self,
        from_date: date,
        strategy: SnoozeStrategy,
        specific_date: date | None
    ) -> date:
        """Calculate new due date based on snooze strategy."""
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
                    raise ValueError("specific_date required for SPECIFIC_DATE strategy")
                return specific_date
    
    def get_dashboard_data(self, query: str | None = None) -> dict:
        """Get structured data for dashboard rendering, with optional search filtering.
        
        Args:
            query: Optional search string for case-insensitive substring match on content.
                   When provided, filters all reminders and includes completed matches.
        
        Returns:
            {
                'overdue': [Reminder, ...],  # Sorted by priority (HIGH first)
                'today': [Reminder, ...],    # Sorted by priority (HIGH first)
                'calendar_view': [           # 3 weeks (current + next 2), empty list when searching
                    {
                        'week_label': 'This Week',
                        'days': [
                            {
                                'day_name': 'Mon',
                                'day_num': 2,
                                'date': date,
                                'is_past': bool,
                                'is_today': bool,
                                'priorities': {'HIGH': 1, 'NORMAL': 2, 'LOW': 0, 'COMPLETED': 1}
                            },
                            ...
                        ]
                    },
                    ...
                ],
                'this_week_by_day': {
                    'Tuesday': [Reminder, ...],    # Remaining days this week
                    'Wednesday': [Reminder, ...],  # Each list sorted by priority
                    ...
                },
                'upcoming_by_week': {
                    'Week of Feb 9': [Reminder, ...],  # Future weeks only
                    ...
                },
                'completed': [Reminder, ...],  # Only present when searching; sorted by completed_at desc
                'search_query': str | None,    # The active search query (None when not searching)
                'total_results': int,          # Total matching reminders (0 when not searching)
            }
        
        Search Behavior:
            - When query is None or empty: normal dashboard (completed/search_query/total_results absent)
            - When query is provided: all reminders filtered by case-insensitive substring on content.
              Pending matches grouped into existing sections. Completed matches added to 'completed'.
              Calendar view returns empty list to signal template to hide it.
        
        Sorting:
            Within each group, reminders are sorted by priority descending:
            HIGH > NORMAL > LOW
        
        Calendar View:
            - Displays 3 weeks (current + next 2) as a grid
            - Each day shows counts of reminders by priority (HIGH, NORMAL, LOW)
            - Also shows COMPLETED reminders count (displayed as light green dots)
            - Today is highlighted, past days are dimmed
            - Overdue aggregation: Pending reminders with due_date < today are
              counted in today's cell (by their priority), so the calendar reflects
              the total actionable items for today (overdue + due today). Past
              completed reminders remain on their original dates.
        
        Week Splitting:
            - this_week_by_day: Contains reminders from tomorrow until Sunday of current week
            - upcoming_by_week: Contains reminders from next week onwards
        """
        all_reminders = self.repository.get_all()
        today = date.today()
        
        # Filter and group reminders
        # Split upcoming into this_week (by day) and future_weeks (by week)
        # Sort each group by priority using _sort_by_priority()
        # Implementation details...
        pass
    
    def _filter_by_query(self, reminders: list[Reminder], query: str) -> list[Reminder]:
        """Filter reminders by case-insensitive substring match on content.
        
        Args:
            reminders: List of reminders to filter
            query: Search string to match against content
            
        Returns:
            Filtered list containing only reminders whose content contains the query
        """
        query_lower = query.lower()
        return [r for r in reminders if query_lower in r.content.lower()]
    
    def _sort_by_priority(self, reminders: list[Reminder]) -> list[Reminder]:
        """Sort reminders by priority (HIGH first, then NORMAL, then LOW).
        
        Uses priority order mapping: HIGH=0, NORMAL=1, LOW=2
        """
        priority_order = {
            ReminderPriority.HIGH: 0,
            ReminderPriority.NORMAL: 1,
            ReminderPriority.LOW: 2,
        }
        return sorted(reminders, key=lambda r: priority_order[r.priority])
```

### 3.4 Presentation Layer

#### 3.4.1 Jinja2 Custom Filters

To enable URL linkification in templates, register custom filters during app initialization:

```python
from fastapi.templating import Jinja2Templates
from .services.text_utils import linkify_urls

templates = Jinja2Templates(directory="src/reminders/templates")
templates.env.filters["linkify"] = linkify_urls
```

**Usage in Templates:**

```jinja2
<!-- In reminder_item.html -->
<div class="reminder-text">{{ reminder.content | linkify | safe }}</div>
```

**Why custom filter?**
- Keeps template logic declarative and clean
- Centralizes URL processing logic
- Easy to test independently
- Follows Jinja2 best practices

**Security Note:**
The `safe` filter is used because `linkify_urls()` already performs HTML escaping on non-URL content and generates trusted HTML for anchor tags. This prevents XSS while allowing legitimate HTML links.

#### 3.4.2 Snooze Menu Interaction Rules

The snooze dropdown uses client-side JavaScript for open/close behavior.

**Interaction requirement:**
- Clicking or interacting with the date picker must not close the snooze menu.

**Implementation approach:**
- Close on pointer/click events only when the event did not occur within `.snooze-menu` or `.snooze-dropdown`.
- Use `event.composedPath()` when available to correctly detect clicks inside native date picker UI.
- Keep lightweight debug logging behind a `window.REMINDERS_DEBUG` flag for troubleshooting.

### 3.5 API Layer (`api/`)

#### 3.5.1 Pydantic Schemas

Request/response models for type safety and validation.

```python
from pydantic import BaseModel, Field, validator
from datetime import date
from uuid import UUID
from ..models.enums import SnoozeStrategy

class CreateReminderRequest(BaseModel):
    """Request body for creating a reminder."""
    content: str = Field(..., min_length=1, max_length=5000)
    due_date: date | None = None
    priority: ReminderPriority | None = None  # Defaults to NORMAL if not provided
    
    class Config:
        json_schema_extra = {
            "example": {
                "content": "Review Q4 performance metrics",
                "due_date": "2025-11-25",
                "priority": "HIGH"
            }
        }

class ReminderResponse(BaseModel):
    """API response for a single reminder."""
    id: UUID
    content: str
    due_date: date
    priority: str  # LOW, NORMAL, or HIGH
    status: str
    created_at: str
    completed_at: str | None = None
    
    class Config:
        from_attributes = True  # Allow from ORM/dataclass

class SnoozeReminderRequest(BaseModel):
    """Request body for snoozing a reminder."""
    strategy: SnoozeStrategy
    specific_date: date | None = None
    
    @validator('specific_date')
    def validate_specific_date(cls, v, values):
        """Ensure specific_date is provided when strategy requires it."""
        if values.get('strategy') == SnoozeStrategy.SPECIFIC_DATE and v is None:
            raise ValueError('specific_date required for SPECIFIC_DATE strategy')
        return v

class UpdateReminderRequest(BaseModel):
    """Request body for updating a reminder's content and/or priority."""
    content: str | None = Field(None, min_length=1, max_length=5000)
    priority: ReminderPriority | None = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "content": "Updated reminder content",
                "priority": "HIGH"
            }
        }
```

**Why Pydantic?**
- Automatic validation and parsing
- OpenAPI schema generation
- Type safety with IDE support
- Clear error messages for invalid requests

#### 3.5.2 FastAPI Routes

```python
from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from uuid import UUID

app = FastAPI(title="Reminders API", version="1.0.0")
templates = Jinja2Templates(directory="src/reminders/templates")

# Dependency injection for service
def get_reminder_service() -> ReminderService:
    """Provide ReminderService instance with dependencies."""
    # This function will initialize the repository and settings
    # and inject them into the ReminderService.
    # from ..config import settings
    # from ..repositories.csv_repository import CSVReminderRepository
    # repo = CSVReminderRepository(settings.csv_path)
    # return ReminderService(repository=repo, settings=settings)
    pass

@app.get("/", response_class=HTMLResponse)
async def dashboard(
    request: Request,
    q: str | None = Query(None, description="Search query for filtering reminders by content"),
    service: ReminderService = Depends(get_reminder_service),
):
    """Render the main dashboard with optional search filtering."""
    data = service.get_dashboard_data(query=q)
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "data": data
    })

@app.post("/reminders", response_model=ReminderResponse, status_code=201)
async def create_reminder(
    request: CreateReminderRequest,
    service: ReminderService = Depends(get_reminder_service)
):
    """Create a new reminder."""
    try:
        reminder = service.create_reminder(request.content, request.due_date)
        return ReminderResponse.from_orm(reminder)
    except Exception as e:
        logger.error(f"Failed to create reminder: {e}")
        raise HTTPException(status_code=500, detail="Failed to create reminder")

@app.post("/reminders/{reminder_id}/complete", response_model=ReminderResponse)
async def complete_reminder(
    reminder_id: UUID,
    service: ReminderService = Depends(get_reminder_service)
):
    """Mark a reminder as completed."""
    try:
        reminder = service.complete_reminder(reminder_id)
        return ReminderResponse.from_orm(reminder)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to complete reminder {reminder_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to complete reminder")

@app.post("/reminders/{reminder_id}/snooze", response_model=ReminderResponse)
async def snooze_reminder(
    reminder_id: UUID,
    request: SnoozeReminderRequest,
    service: ReminderService = Depends(get_reminder_service)
):
    """Snooze a reminder to a future date."""
    try:
        reminder = service.snooze_reminder(
            reminder_id,
            request.strategy,
            request.specific_date
        )
        return ReminderResponse.from_orm(reminder)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to snooze reminder {reminder_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to snooze reminder")

@app.put("/reminders/{reminder_id}", response_model=ReminderResponse)
async def update_reminder(
    reminder_id: UUID,
    request: UpdateReminderRequest,
    service: ReminderService = Depends(get_reminder_service)
):
    """Update a reminder's content and/or priority."""
    try:
        reminder = service.update_reminder(
            reminder_id,
            content=request.content,
            priority=request.priority
        )
        return ReminderResponse.from_orm(reminder)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to update reminder {reminder_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to update reminder")

@app.delete("/reminders/{reminder_id}", status_code=204)
async def delete_reminder(
    reminder_id: UUID,
    service: ReminderService = Depends(get_reminder_service)
):
    """Delete a reminder permanently."""
    try:
        service.delete_reminder(reminder_id)
        return None
    except ReminderNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to delete reminder {reminder_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete reminder")
```

### 3.5 Configuration Management

```python
from pydantic_settings import BaseSettings
from pathlib import Path

class Settings(BaseSettings):
    """Application configuration with environment variable support.
    
    Why pydantic-settings?
    - Type validation for config values
    - Automatic .env file loading
    - Clear defaults with documentation
    """
    
    # Server
    host: str = "127.0.0.1"
    port: int = 8001
    reload: bool = False  # Auto-reload in development
    
    # Storage
    data_dir: Path = Path("data")
    csv_filename: str = "reminders.csv"
    
    # Defaults
    default_creation_strategy: SnoozeStrategy = SnoozeStrategy.EARLY_NEXT_WEEK
    
    # Logging
    log_level: str = "INFO"
    log_format: str = "json"  # or "text" for development
    
    class Config:
        env_file = ".env"
        env_prefix = "REMINDERS_"
    
    @property
    def csv_path(self) -> Path:
        """Full path to CSV file."""
        return self.data_dir / self.csv_filename

# Global settings instance
settings = Settings()
```

## 4. Data Model & Storage

### 4.1 CSV Schema

```csv
id,content,due_date,priority,status,created_at,completed_at
550e8400-e29b-41d4-a716-446655440000,"Review Q4 metrics",2025-11-25,HIGH,PENDING,2025-11-21T10:30:00,
550e8400-e29b-41d4-a716-446655440001,"Submit report",2025-11-20,NORMAL,COMPLETED,2025-11-18T09:00:00,2025-11-20T14:30:00
```

**Column Specifications:**
- `id`: UUID string (36 characters with hyphens)
- `content`: Quoted string (supports newlines, commas)
- `due_date`: ISO 8601 date (YYYY-MM-DD)
- `priority`: LOW, NORMAL, or HIGH (defaults to NORMAL for backward compatibility)
- `status`: PENDING or COMPLETED
- `created_at`: ISO 8601 timestamp (YYYY-MM-DDTHH:MM:SS)
- `completed_at`: ISO 8601 timestamp (nullable, empty for PENDING items)

**Backward Compatibility:**
- Existing CSV files without the `priority` column are supported
- Missing priority values default to NORMAL when reading

**CSV Format Decisions:**
- Use Python's `csv.QUOTE_MINIMAL` for proper escaping
- UTF-8 encoding for international characters
- Unix line endings (`\n`)

### 4.2 Error Handling for Storage

```python
class StorageError(Exception):
    """Base exception for storage-related errors."""
    pass

class CorruptedDataError(StorageError):
    """Raised when CSV data cannot be parsed."""
    pass

class LockTimeoutError(StorageError):
    """Raised when file lock cannot be acquired."""
    pass
```

**Error Recovery Strategy:**
1. **Corrupted CSV**: Log error, backup corrupted file, create fresh CSV
2. **Lock Timeout**: Retry with exponential backoff (max 3 attempts)
3. **Disk Full**: Surface error to user, suggest cleanup

## 5. Logging Strategy

### 5.1 Logging Levels

```python
import logging
import structlog

# Structured logging configuration
def configure_logging(settings: Settings):
    """Configure application-wide logging."""
    
    processors = [
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]
    
    if settings.log_format == "json":
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer())
    
    structlog.configure(
        processors=processors,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
```

### 5.2 What to Log

**INFO Level:**
- Application startup/shutdown
- Reminder created/completed/snoozed
- Dashboard accessed

**WARNING Level:**
- CSV parsing recoverable errors
- File lock retries
- Missing optional configuration

**ERROR Level:**
- CSV corruption requiring backup
- Lock timeout failures
- Unexpected exceptions in API handlers

**DEBUG Level:**
- Repository method calls with parameters
- Date calculation details
- File I/O operations

**Example:**
```python
logger.info(
    "reminder_created",
    reminder_id=str(reminder.id),
    due_date=str(reminder.due_date),
    has_content=len(reminder.content) > 0
)
```

## 6. Testing Strategy

### 6.1 Test Coverage Requirements

- **Unit Tests**: >90% coverage for business logic
- **Integration Tests**: All API endpoints
- **Edge Cases**: Date boundaries (weekends, year end), empty states

### 6.2 Test Structure

```python
# tests/unit/test_date_utils.py
import pytest
from datetime import date
from reminders.services import date_utils

class TestNextWorkingDay:
    """Test suite for get_next_working_day function."""
    
    @pytest.mark.parametrize("input_date,expected", [
        (date(2025, 11, 21), date(2025, 11, 24)),  # Friday -> Monday
        (date(2025, 11, 22), date(2025, 11, 24)),  # Saturday -> Monday
        (date(2025, 11, 20), date(2025, 11, 21)),  # Thursday -> Friday
    ])
    def test_next_working_day(self, input_date, expected):
        """Test next working day calculation."""
        assert date_utils.get_next_working_day(input_date) == expected

# tests/conftest.py
import pytest
from pathlib import Path
from reminders.repositories.csv_repository import CSVReminderRepository

@pytest.fixture
def temp_csv_repo(tmp_path):
    """Provide a temporary CSV repository for testing."""
    csv_path = tmp_path / "test_reminders.csv"
    return CSVReminderRepository(csv_path)

@pytest.fixture
def sample_reminder():
    """Provide a sample reminder for testing."""
    return Reminder(
        id=uuid4(),
        content="Test reminder",
        due_date=date.today(),
        status=ReminderStatus.PENDING,
        created_at=datetime.now()
    )
```

### 6.3 Testing Principles

1. **Arrange-Act-Assert**: Clear test structure
2. **One Assertion Per Test**: Focused, debuggable tests
3. **Parameterized Tests**: Cover edge cases efficiently
4. **Fixtures**: Reusable test data and setup
5. **Mocking**: Use for external dependencies only (file I/O in integration tests)

## 7. Dependencies

### 7.1 Core Dependencies

```toml
[project]
dependencies = [
    "fastapi>=0.104.0",
    "uvicorn[standard]>=0.24.0",
    "pydantic>=2.5.0",
    "pydantic-settings>=2.1.0",
    "jinja2>=3.1.2",
    "python-multipart>=0.0.6",  # For form data
    "structlog>=23.2.0",
]
```

### 7.2 Development Dependencies

```toml
[project.optional-dependencies]
dev = [
    "pytest>=7.4.0",
    "pytest-cov>=4.1.0",
    "pytest-asyncio>=0.21.0",
    "httpx>=0.25.0",  # For testing FastAPI
    "black>=23.11.0",
    "isort>=5.12.0",
    "flake8>=6.1.0",
    "mypy>=1.7.0",
]
```

**Why these versions?**
- FastAPI 0.104+: Latest features and security patches
- Pydantic 2.x: Performance improvements, better validation
- Pytest 7.x: Modern fixtures and parametrization
- All versions pinned to major.minor for reproducibility

## 8. Error Handling

### 8.1 Exception Hierarchy

```python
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
```

### 8.2 API Error Responses

Standardized error response format:

```json
{
    "detail": "Human-readable error message",
    "error_code": "REMINDER_NOT_FOUND",
    "timestamp": "2025-11-21T10:30:00Z"
}
```

### 8.3 Error Handling Patterns

To ensure consistent, structured error responses as defined in section 8.2, the application will use FastAPI's custom exception handlers instead of generic `HTTPException` calls in the routes. This centralizes error handling logic.

```python
from fastapi import Request
from fastapi.responses import JSONResponse
from datetime import datetime

# In main.py or a dedicated error_handlers.py module
def setup_exception_handlers(app: FastAPI):
    @app.exception_handler(ReminderNotFoundError)
    async def reminder_not_found_handler(request: Request, exc: ReminderNotFoundError):
        return JSONResponse(
            status_code=404,
            content={
                "detail": str(exc),
                "error_code": "REMINDER_NOT_FOUND",
                "timestamp": datetime.now().isoformat()
            }
        )

    @app.exception_handler(StorageError)
    async def storage_error_handler(request: Request, exc: StorageError):
        logger.error("Storage error", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "detail": "A storage operation failed.",
                "error_code": "STORAGE_ERROR",
                "timestamp": datetime.now().isoformat()
            }
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        logger.error("Unexpected internal server error", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "detail": "An unexpected internal server error occurred.",
                "error_code": "INTERNAL_SERVER_ERROR",
                "timestamp": datetime.now().isoformat()
            }
        )
```
This approach removes error-handling `try...except` blocks from the route handlers, making them cleaner and more focused on the business logic.

## 9. Performance Considerations

### 9.1 Expected Performance

**Target Metrics:**
- CSV read operation: <10ms for 1000 reminders
- CSV write operation: <50ms for 1000 reminders
- Dashboard render: <100ms total
- API response time: <200ms (95th percentile)

### 9.2 Optimization Strategy

**Current Design (No Premature Optimization):**
- Load entire CSV into memory
- Simple linear search for queries
- No caching layer

**Future Optimizations (Only if needed):**
1. In-memory index for ID lookups
2. SQLite migration for >10K reminders
3. Frontend caching with service workers

**Why defer optimization?**
- Personal use case (~100-500 reminders)
- CSV operations are fast enough
- Measure first, then optimize bottlenecks

## 10. Security Considerations

### 10.1 Current Scope (Localhost Only)

Since the application runs on localhost:
- No authentication required
- No HTTPS (not exposed to network)
- No CSRF protection needed
- No rate limiting

### 10.2 Future Security (If Network-Exposed)

If deployed to network:
1. **Authentication**: HTTP Basic Auth or token-based
2. **HTTPS**: Use Let's Encrypt certificate
3. **CSRF**: Enable FastAPI CSRF middleware
4. **Rate Limiting**: Use slowapi for DOS protection
5. **Input Sanitization**: Already handled by Pydantic

## 11. Deployment

### 11.1 Local Development

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -e ".[dev]"

# Run application
uvicorn reminders.main:app --host 127.0.0.1 --port 8001 --reload
```

### 11.2 Production (Localhost)

```bash
# Install production dependencies only
pip install -e .

# Run with optimized settings
uvicorn reminders.main:app --host 127.0.0.1 --port 8001 --workers 1
```

**Why single worker?**
- CSV file-based storage requires sequential access
- Personal use doesn't need concurrency
- Simplifies deployment

### 11.3 Systemd Service (Optional)

For auto-start on system boot:

```ini
[Unit]
Description=Reminders Application
After=network.target

[Service]
Type=simple
User=your-username
WorkingDirectory=/path/to/reminders
Environment="PATH=/path/to/venv/bin"
ExecStart=/path/to/venv/bin/uvicorn reminders.main:app --host 127.0.0.1 --port 8001
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

## 12. Future Enhancements

### 12.1 Potential Features (Out of Initial Scope)

1. **Recurring Reminders**: Weekly/monthly patterns
2. **Tags/Categories**: Organize reminders by project
3. ~~**Search**: Full-text search in content~~ (Implemented: case-insensitive substring search via `GET /?q=`)
4. **Notifications**: Browser notifications for due items
5. **Mobile App**: iOS/Android companion app
6. **AI Integration**: Natural language input parsing

### 12.2 Technical Improvements

1. **Database Migration**: SQLite for better query performance
2. **Caching Layer**: Redis for frequently accessed data
3. **API Versioning**: `/api/v1/` prefix for future changes
4. **GraphQL**: More flexible querying for complex UIs
5. **WebSocket**: Real-time updates for multiple clients

## 13. Open Questions & Decisions

### 13.1 Resolved Design Decisions

| Question | Decision | Rationale |
|----------|----------|-----------|
| Storage format? | CSV | Simple, human-readable, no DB setup |
| Web framework? | FastAPI | Modern, fast, excellent type support |
| Template engine? | Jinja2 | Standard, well-documented, FastAPI integration |
| Date handling? | stdlib datetime | No timezone complexity needed |
| Authentication? | None (localhost) | Not needed for personal use |

### 13.2 Deferred Decisions

- **Backup Strategy**: Manual vs. automated CSV backups
- **Data Migration**: How to handle schema changes in CSV
- **Timezone Support**: Local time vs. UTC storage

## 14. Implementation Checklist

Based on this technical design, implement in this order:

- [ ] 1. Project structure and dependencies (`pyproject.toml`)
- [ ] 2. Configuration module (`config.py`)
- [ ] 3. Models layer (enums, Reminder dataclass)
- [ ] 4. Date utilities with tests
- [ ] 5. Repository interface and CSV implementation
- [ ] 6. Service layer with business logic
- [ ] 7. API schemas (Pydantic models)
- [ ] 8. FastAPI routes and dependency injection
- [ ] 9. Jinja2 templates (dashboard, components)
- [ ] 10. Static assets (CSS, minimal JS)
- [ ] 11. Integration tests for API
- [ ] 12. Logging configuration
- [ ] 13. Error handling and recovery
- [ ] 14. Documentation (README, API docs)

---

## Summary

This technical design provides a solid foundation for the Reminders application with:

✅ **Clear Architecture**: Layered design with separation of concerns  
✅ **Testability**: Each layer independently testable  
✅ **Maintainability**: Modular code following SOLID principles  
✅ **Simplicity**: No over-engineering for the use case  
✅ **Type Safety**: Full type annotations with mypy validation  
✅ **Observability**: Comprehensive logging strategy  
✅ **Documentation**: Design decisions explained with rationale  

The design balances simplicity (CSV storage, no auth) with professional engineering practices (layered architecture, comprehensive testing, proper error handling). It provides a clear blueprint for implementation while leaving room for future enhancements.


