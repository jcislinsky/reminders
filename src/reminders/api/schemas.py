"""Pydantic request/response models for API.

Why Pydantic?
- Automatic validation and parsing
- OpenAPI schema generation
- Type safety with IDE support
- Clear error messages for invalid requests
"""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from reminders.models.enums import ReminderPriority, SnoozeStrategy


class CreateReminderRequest(BaseModel):
    """Request body for creating a reminder."""

    content: str = Field(..., min_length=1, max_length=5000, description="Reminder content")
    due_date: date | None = Field(None, description="Optional due date (YYYY-MM-DD)")
    priority: ReminderPriority | None = Field(
        None, description="Priority level (LOW, NORMAL, HIGH). Defaults to NORMAL"
    )

    class Config:
        """Pydantic configuration."""

        json_schema_extra = {
            "example": {"content": "Review Q4 performance metrics", "due_date": "2025-11-25", "priority": "HIGH"}
        }


class ReminderResponse(BaseModel):
    """API response for a single reminder."""

    id: UUID
    content: str
    due_date: date
    priority: str  # LOW, NORMAL, or HIGH
    status: str
    created_at: datetime
    completed_at: datetime | None = None

    class Config:
        """Pydantic configuration."""

        from_attributes = True  # Allow from ORM/dataclass


class UpdateReminderRequest(BaseModel):
    """Request body for updating a reminder's content and/or priority."""

    content: str | None = Field(None, min_length=1, max_length=5000, description="New content (optional)")
    priority: ReminderPriority | None = Field(None, description="New priority level (optional)")

    class Config:
        """Pydantic configuration."""

        json_schema_extra = {"example": {"content": "Updated reminder content", "priority": "HIGH"}}


class SnoozeReminderRequest(BaseModel):
    """Request body for snoozing a reminder."""

    strategy: SnoozeStrategy = Field(..., description="Snooze strategy to apply")
    specific_date: date | None = Field(None, description="Required if strategy is SPECIFIC_DATE")

    @field_validator("specific_date")
    @classmethod
    def validate_specific_date(cls, v, info):
        """Ensure specific_date is provided when strategy requires it."""
        strategy = info.data.get("strategy")
        if strategy == SnoozeStrategy.SPECIFIC_DATE and v is None:
            raise ValueError("specific_date required for SPECIFIC_DATE strategy")
        return v

    class Config:
        """Pydantic configuration."""

        json_schema_extra = {
            "examples": [
                {"strategy": "next_working_day"},
                {"strategy": "early_next_week"},
                {"strategy": "specific_date", "specific_date": "2025-12-01"},
            ]
        }


class ErrorResponse(BaseModel):
    """Standardized error response."""

    detail: str = Field(..., description="Human-readable error message")
    error_code: str = Field(..., description="Machine-readable error code")
    timestamp: datetime = Field(..., description="When the error occurred")
