"""Application configuration with environment variable support.

Why pydantic-settings?
- Type validation for config values
- Automatic .env file loading
- Clear defaults with documentation
"""

from pathlib import Path

from pydantic_settings import BaseSettings

from reminders.models.enums import SnoozeStrategy


class Settings(BaseSettings):
    """Application configuration with environment variable support."""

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
        """Pydantic configuration."""

        env_file = ".env"
        env_prefix = "REMINDERS_"

    @property
    def csv_path(self) -> Path:
        """Full path to CSV file.

        Returns:
            Path to the CSV file
        """
        return self.data_dir / self.csv_filename


# Global settings instance
settings = Settings()
