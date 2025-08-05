.PHONY: help clean test coverage lint format install install-dev docs

help:
	@echo "Available commands:"
	@echo "  make install      Install package in editable mode"
	@echo "  make install-dev  Install with development dependencies"
	@echo "  make test         Run tests"
	@echo "  make coverage     Run tests with coverage report"
	@echo "  make lint         Run linters (flake8, mypy)"
	@echo "  make format       Format code with black and isort"
	@echo "  make docs         Build documentation"
	@echo "  make clean        Remove build artifacts"

install:
	pip install -e .

install-dev:
	pip install -e ".[dev]"
	pre-commit install

test:
	pytest tests/

coverage:
	pytest tests/ --cov=backbonus --cov-report=html --cov-report=term

lint:
	flake8 backbonus tests
	mypy backbonus --ignore-missing-imports

format:
	black backbonus tests
	isort backbonus tests

docs:
	cd docs && make html

clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info
	rm -rf .coverage
	rm -rf htmlcov/
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
