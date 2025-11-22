.PHONY: help install dev-install test lint format clean docker-up docker-down run-jira run-notion run-gitlab run-slack

help:
	@echo "Available commands:"
	@echo "  make install       - Install production dependencies"
	@echo "  make dev-install   - Install development dependencies"
	@echo "  make test          - Run tests with coverage"
	@echo "  make lint          - Run linters (ruff, mypy)"
	@echo "  make format        - Format code with black"
	@echo "  make clean         - Clean up generated files"
	@echo "  make docker-up     - Start all services with Docker Compose"
	@echo "  make docker-down   - Stop all Docker services"
	@echo "  make run-jira      - Run Jira MCP server locally"
	@echo "  make run-notion    - Run Notion MCP server locally"
	@echo "  make run-gitlab    - Run GitLab MCP server locally"
	@echo "  make run-slack     - Run Slack MCP server locally"

install:
	pip install -r requirements.txt

dev-install:
	pip install -r requirements.txt
	pip install -e ".[dev]"

test:
	pytest --cov=connectors --cov=shared --cov-report=term-missing --cov-report=html

lint:
	ruff check .
	mypy connectors/ shared/

format:
	black connectors/ shared/ tests/
	ruff check --fix .

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache .coverage htmlcov .mypy_cache .ruff_cache

docker-up:
	cd docker && docker-compose up -d

docker-down:
	cd docker && docker-compose down

docker-logs:
	cd docker && docker-compose logs -f

run-jira:
	uvicorn connectors.jira.server:app --host 0.0.0.0 --port 8001 --reload

run-notion:
	uvicorn connectors.notion.server:app --host 0.0.0.0 --port 8002 --reload

run-gitlab:
	uvicorn connectors.gitlab.server:app --host 0.0.0.0 --port 8003 --reload

run-slack:
	uvicorn connectors.slack.server:app --host 0.0.0.0 --port 8004 --reload
