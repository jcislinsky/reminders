"""Structured logging configuration.

Logging Strategy:
- INFO: Application startup/shutdown, CRUD operations, dashboard access
- WARNING: CSV parsing recoverable errors, file lock retries, missing optional configuration
- ERROR: CSV corruption requiring backup, lock timeout failures, unexpected exceptions
- DEBUG: Repository method calls with parameters, date calculation details, file I/O operations
"""

import logging
import sys
from typing import Any

import structlog

from reminders.config import Settings


def configure_logging(settings: Settings) -> None:
    """Configure application-wide logging.

    Args:
        settings: Application settings
    """
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, settings.log_level.upper()),
    )

    # Configure structlog processors
    processors = [
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    # Add appropriate renderer based on format
    if settings.log_format == "json":
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer())

    # Configure structlog
    structlog.configure(
        processors=processors,  # type: ignore
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    logger: Any = structlog.get_logger(__name__)
    logger.info("logging_configured", log_level=settings.log_level, log_format=settings.log_format)
