"""FastAPI routes for reminders API."""

from typing import Any
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from reminders.api.schemas import (
    CreateReminderRequest,
    ReminderResponse,
    SnoozeReminderRequest,
    UpdateReminderRequest,
)
from reminders.config import settings
from reminders.exceptions import InvalidDateError, ReminderNotFoundError, StorageError
from reminders.repositories.csv_repository import CSVReminderRepository
from reminders.services.reminder_service import ReminderService
from reminders.services.text_utils import linkify_urls

logger: Any = structlog.get_logger(__name__)

# Initialize templates
templates = Jinja2Templates(directory="src/reminders/templates")

# Register custom Jinja2 filters
templates.env.filters["linkify"] = linkify_urls

# Create router
router = APIRouter()


def get_reminder_service() -> ReminderService:
    """Provide ReminderService instance with dependencies.

    This function initializes the repository and settings
    and injects them into the ReminderService.

    Returns:
        Configured ReminderService instance
    """
    repo = CSVReminderRepository(settings.csv_path)
    return ReminderService(repository=repo, settings=settings)


@router.get("/", response_class=HTMLResponse)
async def dashboard(
    request: Request,
    q: str | None = Query(None, description="Search query for filtering reminders by content"),
    service: ReminderService = Depends(get_reminder_service),
):
    """Render the main dashboard with optional search filtering.

    Args:
        request: FastAPI request object
        q: Optional search query for filtering reminders by content
        service: Injected reminder service

    Returns:
        Rendered HTML template
    """
    try:
        data = service.get_dashboard_data(query=q)
        logger.info("dashboard_accessed", search_query=q)
        return templates.TemplateResponse("dashboard.html", {"request": request, "data": data})
    except Exception as e:
        logger.error("dashboard_render_failed", error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to load dashboard")


@router.post("/reminders", response_model=ReminderResponse, status_code=201)
async def create_reminder(request: CreateReminderRequest, service: ReminderService = Depends(get_reminder_service)):
    """Create a new reminder.

    Args:
        request: Request body with reminder data
        service: Injected reminder service

    Returns:
        Created reminder

    Raises:
        HTTPException: If creation fails
    """
    try:
        reminder = service.create_reminder(request.content, request.due_date, request.priority)
        logger.info("api_reminder_created", reminder_id=str(reminder.id), priority=reminder.priority.value)
        return ReminderResponse(
            id=reminder.id,
            content=reminder.content,
            due_date=reminder.due_date,
            priority=reminder.priority.value,
            status=reminder.status.value,
            created_at=reminder.created_at,
            completed_at=reminder.completed_at,
        )
    except StorageError as e:
        logger.error("reminder_creation_failed", error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to create reminder")
    except Exception as e:
        logger.error("unexpected_error_creating_reminder", error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail="An unexpected error occurred")


@router.post("/reminders/{reminder_id}/complete", response_model=ReminderResponse)
async def complete_reminder(reminder_id: UUID, service: ReminderService = Depends(get_reminder_service)):
    """Mark a reminder as completed.

    Args:
        reminder_id: UUID of the reminder
        service: Injected reminder service

    Returns:
        Updated reminder

    Raises:
        HTTPException: If reminder not found or update fails
    """
    try:
        reminder = service.complete_reminder(reminder_id)
        logger.info("api_reminder_completed", reminder_id=str(reminder_id))
        return ReminderResponse(
            id=reminder.id,
            content=reminder.content,
            due_date=reminder.due_date,
            priority=reminder.priority.value,
            status=reminder.status.value,
            created_at=reminder.created_at,
            completed_at=reminder.completed_at,
        )
    except ReminderNotFoundError as e:
        logger.warning("reminder_not_found_for_completion", reminder_id=str(reminder_id))
        raise HTTPException(status_code=404, detail=str(e))
    except StorageError as e:
        logger.error("reminder_completion_failed", reminder_id=str(reminder_id), error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to complete reminder")
    except Exception as e:
        logger.error("unexpected_error_completing_reminder", reminder_id=str(reminder_id), error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail="An unexpected error occurred")


@router.post("/reminders/{reminder_id}/snooze", response_model=ReminderResponse)
async def snooze_reminder(
    reminder_id: UUID,
    request: SnoozeReminderRequest,
    service: ReminderService = Depends(get_reminder_service),
):
    """Snooze a reminder to a future date.

    Args:
        reminder_id: UUID of the reminder
        request: Request body with snooze strategy
        service: Injected reminder service

    Returns:
        Updated reminder

    Raises:
        HTTPException: If reminder not found, invalid date, or update fails
    """
    try:
        reminder = service.snooze_reminder(reminder_id, request.strategy, request.specific_date)
        logger.info(
            "api_reminder_snoozed",
            reminder_id=str(reminder_id),
            strategy=request.strategy.value,
            new_due_date=str(reminder.due_date),
        )
        return ReminderResponse(
            id=reminder.id,
            content=reminder.content,
            due_date=reminder.due_date,
            priority=reminder.priority.value,
            status=reminder.status.value,
            created_at=reminder.created_at,
            completed_at=reminder.completed_at,
        )
    except ReminderNotFoundError as e:
        logger.warning("reminder_not_found_for_snooze", reminder_id=str(reminder_id))
        raise HTTPException(status_code=404, detail=str(e))
    except InvalidDateError as e:
        logger.warning("invalid_snooze_date", reminder_id=str(reminder_id), error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except StorageError as e:
        logger.error("reminder_snooze_failed", reminder_id=str(reminder_id), error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to snooze reminder")
    except Exception as e:
        logger.error("unexpected_error_snoozing_reminder", reminder_id=str(reminder_id), error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail="An unexpected error occurred")


@router.put("/reminders/{reminder_id}", response_model=ReminderResponse)
async def update_reminder(
    reminder_id: UUID,
    request: UpdateReminderRequest,
    service: ReminderService = Depends(get_reminder_service),
):
    """Update a reminder's content and/or priority.

    Args:
        reminder_id: UUID of the reminder
        request: Request body with optional content and priority
        service: Injected reminder service

    Returns:
        Updated reminder

    Raises:
        HTTPException: If reminder not found, already completed, or update fails
    """
    try:
        reminder = service.update_reminder(reminder_id, request.content, request.priority)
        logger.info(
            "api_reminder_updated",
            reminder_id=str(reminder_id),
            content_changed=request.content is not None,
            priority_changed=request.priority is not None,
        )
        return ReminderResponse(
            id=reminder.id,
            content=reminder.content,
            due_date=reminder.due_date,
            priority=reminder.priority.value,
            status=reminder.status.value,
            created_at=reminder.created_at,
            completed_at=reminder.completed_at,
        )
    except ReminderNotFoundError as e:
        logger.warning("reminder_not_found_for_update", reminder_id=str(reminder_id))
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        logger.warning("cannot_update_reminder", reminder_id=str(reminder_id), error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except StorageError as e:
        logger.error("reminder_update_failed", reminder_id=str(reminder_id), error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to update reminder")
    except Exception as e:
        logger.error("unexpected_error_updating_reminder", reminder_id=str(reminder_id), error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail="An unexpected error occurred")


@router.delete("/reminders/{reminder_id}", status_code=204)
async def delete_reminder(reminder_id: UUID, service: ReminderService = Depends(get_reminder_service)):
    """Delete a reminder permanently.

    Args:
        reminder_id: UUID of the reminder
        service: Injected reminder service

    Returns:
        No content on success

    Raises:
        HTTPException: If reminder not found or deletion fails
    """
    try:
        service.delete_reminder(reminder_id)
        logger.info("api_reminder_deleted", reminder_id=str(reminder_id))
        return None
    except ReminderNotFoundError as e:
        logger.warning("reminder_not_found_for_deletion", reminder_id=str(reminder_id))
        raise HTTPException(status_code=404, detail=str(e))
    except StorageError as e:
        logger.error("reminder_deletion_failed", reminder_id=str(reminder_id), error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to delete reminder")
    except Exception as e:
        logger.error("unexpected_error_deleting_reminder", reminder_id=str(reminder_id), error=str(e), exc_info=True)
        raise HTTPException(status_code=500, detail="An unexpected error occurred")
