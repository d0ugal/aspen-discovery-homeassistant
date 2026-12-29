RUFF_VERSION ?= 0.15.9
RUFF = docker run --rm -v "$(PWD)":/src -w /src ghcr.io/astral-sh/ruff:$(RUFF_VERSION)

.PHONY: lint format types test

lint:
	$(RUFF) check .
	$(RUFF) format --check .

format:
	$(RUFF) format .

types:
	uv run --extra dev mypy

test:
	uv run --extra dev pytest --cov

