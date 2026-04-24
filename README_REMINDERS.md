# Reminders Application

A "Follow-up Sentinel" tool designed to capture text or links to revisit later. The application helps prevent mental clutter by allowing you to "set and forget" items until a specific date, at which point they appear in a morning dashboard for action.

## Features

- **Simple Capture**: Add reminders via Web UI or API
- **Smart Snoozing**: Multiple strategies for rescheduling (next working day, early/mid/end of next week, specific date)
- **Dashboard View**: Organized view of overdue, today's, and upcoming reminders
- **CSV Storage**: Simple, human-readable data storage
- **Type-Safe**: Full type annotations with mypy validation
- **Well-Tested**: >90% code coverage with comprehensive unit and integration tests

## Installation

### Prerequisites

- Python 3.13
- uv (recommended) or pip

### Setup

1. Clone the repository (if not already done)

2. Install the package with dependencies:

```bash
# Using uv (recommended - faster)
uv pip install -e ".[test]"

# Or using pip
pip install -e ".[test]"
```

## Running the Application

### Development Mode

```bash
# Using the entry point
python3 -m reminders.main

# Or using uvicorn directly
PYTHONPATH=src uvicorn reminders.main:app --host 127.0.0.1 --port 8001 --reload
```

### Production Mode

```bash
PYTHONPATH=src uvicorn reminders.main:app --host 127.0.0.1 --port 8001
```

The application will be available at `http://127.0.0.1:8001`

## API Endpoints

### Dashboard
- `GET /` - Render the main dashboard (HTML)

### Reminders
- `POST /reminders` - Create a new reminder
  ```json
  {
    "content": "Review Q4 performance metrics",
    "due_date": "2025-11-25"  // Optional, defaults to early next week
  }
  ```

- `POST /reminders/{id}/complete` - Mark a reminder as completed

- `POST /reminders/{id}/snooze` - Snooze a reminder
  ```json
  {
    "strategy": "next_working_day"  // or "early_next_week", "mid_next_week", "end_of_next_week", "specific_date"
    "specific_date": "2025-12-01"   // Required only for "specific_date" strategy
  }
  ```

### API Documentation

Once the application is running, visit:
- Swagger UI: `http://127.0.0.1:8001/docs`
- ReDoc: `http://127.0.0.1:8001/redoc`

## Configuration

The application can be configured using environment variables with the `REMINDERS_` prefix:

```bash
export REMINDERS_HOST="127.0.0.1"
export REMINDERS_PORT=8001
export REMINDERS_LOG_LEVEL="INFO"
export REMINDERS_LOG_FORMAT="json"  # or "text" for development
export REMINDERS_DATA_DIR="data"
export REMINDERS_CSV_FILENAME="reminders.csv"
```

Or create a `.env` file in the project root:

```
REMINDERS_HOST=127.0.0.1
REMINDERS_PORT=8001
REMINDERS_LOG_LEVEL=INFO
REMINDERS_LOG_FORMAT=text
```

## Development

### Running Tests

```bash
# Run all tests
PYTHONPATH=src pytest tests/

# Run with coverage
PYTHONPATH=src pytest tests/ --cov=reminders --cov-report=html

# Run specific test file
PYTHONPATH=src pytest tests/unit/test_models.py -v
```

### Installing Development Tools

```bash
# Using uv (recommended)
uv pip install -e ".[test]"

# Or using pip
pip install -e ".[test]"
```

### Code Quality

The project uses several tools to maintain code quality:

```bash
# Format code
black src/reminders tests
isort src/reminders tests --profile black

# Lint code
flake8 src/reminders --max-line-length=200

# Type check
mypy src/reminders

# Run all quality checks
bash scripts/run-quality-checks.sh
```

## Project Structure

```
reminders/
├── src/reminders/          # Main application code
│   ├── models/            # Domain models (Reminder, enums)
│   ├── repositories/      # Data access layer (CSV storage)
│   ├── services/          # Business logic
│   ├── api/               # FastAPI routes and schemas
│   ├── templates/         # Jinja2 HTML templates
│   └── static/            # CSS and JavaScript
├── tests/                 # Test suite
│   ├── unit/             # Unit tests
│   ├── integration/      # Integration tests
│   └── test_data/        # Sample test data
└── data/                  # Runtime data (reminders.csv)
```

## Architecture

The application follows a layered architecture:

1. **Presentation Layer**: FastAPI routes + Jinja2 templates
2. **Service Layer**: Business logic, date calculations, rules
3. **Repository Layer**: Data access abstraction with CSV
4. **Storage Layer**: CSV file (`reminders.csv`)

Key design principles:
- **Testability**: Each layer can be tested independently
- **Maintainability**: Clear boundaries make code changes localized
- **Type Safety**: Full type annotations throughout
- **Immutability**: Domain models are immutable (frozen dataclasses)

## Snooze Strategies

- **Next Working Day**: Skip weekends (Friday→Monday, Saturday→Monday)
- **Early Next Week**: Coming Monday
- **Mid Next Week**: Coming Wednesday  
- **End of Next Week**: Coming Friday
- **Specific Date**: User-provided date

## Data Storage

Reminders are stored in a CSV file (`data/reminders.csv`) with the following schema:

```csv
id,content,due_date,status,created_at
550e8400-e29b-41d4-a716-446655440000,"Review Q4 metrics",2025-11-25,PENDING,2025-11-21T10:30:00
```

The CSV implementation includes:
- Thread-safe file locking
- Atomic writes (temp file → rename)
- Graceful error recovery

## Troubleshooting

### Module Not Found Error

If you get `ModuleNotFoundError: No module named 'reminders'`, ensure you're setting the PYTHONPATH:

```bash
export PYTHONPATH=/path/to/reminders/src
```

Or run commands with PYTHONPATH prefix:

```bash
PYTHONPATH=src python3 -m pytest tests/
```

### Port Already in Use

If port 8001 is already in use, change it via environment variable:

```bash
export REMINDERS_PORT=8002
```

## License

See the main project LICENSE file.

## Contributing

1. Follow the engineering principles defined in `.cursor/rules/engineering-principles.mdc`
2. Ensure all tests pass before committing
3. Run quality checks: `bash scripts/run-quality-checks.sh`
4. Update documentation as needed

