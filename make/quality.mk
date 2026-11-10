.PHONY: format check coverage test-integration

##@ Quality

format: ##! Format and apply automatic fixes
	uv run ruff format
	uv run ruff check --fix

check: ##! ruff format --check + ruff check + mypy --strict + architecture rules + pytest (no integration)
	uv run ruff format --check
	uv run ruff check
	uv run mypy
	uv run lint-imports
	uv run pytest -m "not integration"

coverage: ## Unit tests with a coverage report: to see what is not tested, not to chase a number
	uv run pytest -m "not integration" --cov=reldoc --cov-report=term-missing

test-integration: ## Integration tests inside bench, with the stack up
	$(BENCH) pytest -m integration tests/integration
