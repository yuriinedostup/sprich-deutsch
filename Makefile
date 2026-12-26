.PHONY: help setup run format check test

help: ## List the commands
	@grep -E '^[a-z]+:.*## ' $(MAKEFILE_LIST) | awk -F ':.*## ' '{printf "  make %-8s %s\n", $$1, $$2}'

setup: ## Install dependencies and git hooks
	uv sync
	uv run pre-commit install

run: ## Run the bot (long polling)
	uv run python -m app.main

format: ## Fix lint issues and format
	uv run ruff check --fix .
	uv run ruff format .

check: ## Check style without changing files
	uv run ruff check .
	uv run ruff format --check .

test: ## Run tests
	uv run pytest
