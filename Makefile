# ==============================================================================
# Makefile — danielpetty.com Fediverse Stack Management
# ==============================================================================

.PHONY: help up down restart logs status test lint setup-pixelfed backup clean

help:
	@echo "Available commands for danielpetty.com:"
	@echo "  make up              - Start all container services in background"
	@echo "  make down            - Stop and remove containers"
	@echo "  make restart         - Restart all container services"
	@echo "  make logs            - Follow container logs"
	@echo "  make status          - Check health and status of all services"
	@echo "  make setup-pixelfed  - Run initial Pixelfed bootstrap and migrations"
	@echo "  make test            - Execute unit tests for Event Stream service"
	@echo "  make lint            - Run Ruff linter on Python services"
	@echo "  make backup          - Dump databases and archive persistent state"
	@echo "  make clean           - Remove temporary files and caches"

up:
	docker compose up -d

down:
	docker compose down

restart:
	docker compose restart

logs:
	docker compose logs -f --tail=100

status:
	docker compose ps

setup-pixelfed:
	./scripts/pixelfed-init.sh

test:
	uv run --directory services/event-stream --extra dev pytest

lint:
	uv run --directory services/event-stream --extra dev ruff check .

backup:
	./scripts/backup.sh

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +
