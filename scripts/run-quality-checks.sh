#!/bin/bash
# This script runs a series of quality checks for the Python project.
# It is designed to be run from the root of the repository and will run
# all checks before exiting, to provide a comprehensive report.

final_exit_code=0

echo "--- Running quality checks in repository root ---"

echo "--- Installing dependencies ---"
uv sync --frozen
uv pip install ".[test]"

echo "--- Running flake8 ---"
uv run flake8 src tests --count --show-source --statistics --max-line-length=200 || final_exit_code=1

echo "--- Running mypy ---"
uv run mypy src tests || final_exit_code=1

echo "--- Running black ---"
uv run black src tests || final_exit_code=1

echo "--- Running isort ---"
uv run isort src tests --profile black || final_exit_code=1

echo "--- Running pytest ---"
uv run pytest --cov || final_exit_code=1

if [ $final_exit_code -eq 0 ]; then
    echo "✅ All checks passed!"
else
    echo "❌ Some checks failed."
fi

exit $final_exit_code
