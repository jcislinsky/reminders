"""Main FastAPI application for reminders."""

from contextlib import asynccontextmanager
from typing import Any

import structlog
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from reminders.api.error_handlers import setup_exception_handlers
from reminders.api.routes import router
from reminders.config import settings
from reminders.logging_config import configure_logging

logger: Any = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events.

    Args:
        app: FastAPI application instance

    Yields:
        Control to the application
    """
    # Startup
    configure_logging(settings)
    logger.info("application_starting", host=settings.host, port=settings.port)

    # Ensure data directory exists
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    logger.info("data_directory_ready", path=str(settings.data_dir))

    yield

    # Shutdown
    logger.info("application_shutting_down")


# Initialize FastAPI app
app = FastAPI(
    title="Reminders API",
    version="1.0.0",
    description="A Follow-up Sentinel tool for managing reminders",
    lifespan=lifespan,
)

# Setup exception handlers
setup_exception_handlers(app)

# Include routes
app.include_router(router)

# Mount static files
try:
    app.mount("/static", StaticFiles(directory="src/reminders/static"), name="static")
except RuntimeError:
    # Static directory might not exist yet during testing
    logger.warning("static_directory_not_found", path="src/reminders/static")


def main():
    """Entry point for running the application."""
    uvicorn.run(
        "reminders.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
