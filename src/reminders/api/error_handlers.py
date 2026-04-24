"""Centralized exception handlers for FastAPI.

This module provides custom exception handlers to ensure consistent,
structured error responses as defined in the API schema.
"""

from datetime import datetime
from typing import Any

import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from reminders.exceptions import ReminderNotFoundError, StorageError

logger: Any = structlog.get_logger(__name__)


def setup_exception_handlers(app: FastAPI) -> None:
    """Setup custom exception handlers for the FastAPI application.

    Args:
        app: FastAPI application instance
    """

    @app.exception_handler(ReminderNotFoundError)
    async def reminder_not_found_handler(request: Request, exc: ReminderNotFoundError):
        """Handle ReminderNotFoundError exceptions.

        Args:
            request: FastAPI request object
            exc: The exception instance

        Returns:
            JSON response with 404 status
        """
        logger.warning("reminder_not_found_exception", path=request.url.path, error=str(exc))
        return JSONResponse(
            status_code=404,
            content={
                "detail": str(exc),
                "error_code": "REMINDER_NOT_FOUND",
                "timestamp": datetime.now().isoformat(),
            },
        )

    @app.exception_handler(StorageError)
    async def storage_error_handler(request: Request, exc: StorageError):
        """Handle StorageError exceptions.

        Args:
            request: FastAPI request object
            exc: The exception instance

        Returns:
            JSON response with 500 status
        """
        logger.error("storage_error_exception", path=request.url.path, error=str(exc), exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "detail": "A storage operation failed.",
                "error_code": "STORAGE_ERROR",
                "timestamp": datetime.now().isoformat(),
            },
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        """Handle all unhandled exceptions.

        Args:
            request: FastAPI request object
            exc: The exception instance

        Returns:
            JSON response with 500 status
        """
        logger.error("unexpected_internal_server_error", path=request.url.path, error=str(exc), exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "detail": "An unexpected internal server error occurred.",
                "error_code": "INTERNAL_SERVER_ERROR",
                "timestamp": datetime.now().isoformat(),
            },
        )
