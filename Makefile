# ==============================================================================
# Makefile — danielpetty.com Fediverse Stack Management
# ==============================================================================

.PHONY: help up down restart logs status test test-gallery-page test-gallery-tiler lint backup clean

help:
	@echo "Available commands for danielpetty.com:"
	@echo "  make up              - Start all container services in background"
	@echo "  make down            - Stop and remove containers"
	@echo "  make restart         - Restart all container services"
	@echo "  make logs            - Follow container logs"
	@echo "  make status          - Check health and status of all services"
	@echo "  make test            - Execute unit tests for Event Stream service"
	@echo "  make test-gallery-page  - Test the logic of the gallery page with Node"
	@echo "  make test-gallery-tiler - Test the gallery tiler in the Pixelfed image"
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

test:
	uv run --directory services/event-stream --extra dev pytest

test-gallery-page:
	node --test k8s/pixelfed/gallery/site/lib.test.js

test-gallery-tiler:
	docker compose run --rm --no-deps --user www-data \
		-v "$(CURDIR)/k8s/pixelfed/gallery/tiler:/tiler:ro" \
		--entrypoint php pixelfed-app /tiler/tile_test.php

lint:
	uv run --directory services/event-stream --extra dev ruff check .

backup:
	./scripts/backup.sh

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +
