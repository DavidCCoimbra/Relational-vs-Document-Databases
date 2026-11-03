.PHONY: install format check

install:
	uv sync --all-groups

format:
	uv run ruff format
	uv run ruff check --fix

check:
	uv run ruff format --check
	uv run ruff check
	uv run mypy
	uv run lint-imports
	uv run pytest -m "not integration"
