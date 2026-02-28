.PHONY: help dev stop clean test lint format typecheck install migrate

help: ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

dev: ## Start all services with Docker Compose
	docker compose up -d

stop: ## Stop all services
	docker compose stop

down: ## Stop and remove all containers
	docker compose down

clean: ## Clean up containers, volumes, and build artifacts
	docker compose down -v
	rm -rf web/node_modules web/.next
	rm -rf api/__pycache__ api/**/__pycache__
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

logs: ## Show logs from all services
	docker compose logs -f

logs-api: ## Show logs from API service
	docker compose logs -f api

logs-web: ## Show logs from web service
	docker compose logs -f web

install: ## Install dependencies locally
	cd web && npm install
	cd api && pip install -r requirements-dev.txt

test: ## Run all tests
	cd web && npm test
	cd api && pytest

test-web: ## Run web tests
	cd web && npm test

test-api: ## Run API tests
	cd api && pytest

lint: ## Run linters on all code
	cd web && npm run lint
	cd api && ruff check .

format: ## Format all code
	cd web && npm run format
	cd api && ruff format .

typecheck: ## Run type checkers
	cd web && npm run typecheck
	cd api && mypy .

migrate: ## Run database migrations
	cd api && alembic upgrade head

migrate-create: ## Create a new migration (usage: make migrate-create MESSAGE="description")
	cd api && alembic revision --autogenerate -m "$(MESSAGE)"

migrate-down: ## Rollback last migration
	cd api && alembic downgrade -1

migrate-history: ## Show migration history
	cd api && alembic history

seed: ## Seed database with sample data
	cd api && python scripts/seed_data.py

import-csv: ## Import sample CSV data (deprecated - use ETL pipeline)
	@echo "⚠️  CSV import is deprecated. Use the ETL pipeline instead:"
	@echo "   cd worker && python jobs/run_2025_initial_load.py"

import-csv-clear: ## (deprecated - use ETL pipeline)
	@echo "⚠️  CSV import is deprecated. Use the ETL pipeline instead:"
	@echo "   cd worker && python jobs/run_2025_initial_load.py"

db-shell: ## Open MySQL shell
	docker compose exec mysql mysql -u sports_user -psports_password sports_analytics

redis-cli: ## Open Redis CLI
	docker compose exec redis redis-cli

build: ## Build all Docker images
	docker compose build

rebuild: ## Rebuild all Docker images from scratch
	docker compose build --no-cache

ps: ## Show status of all services
	docker compose ps

features: ## Compute features for all seasons
	cd worker && python jobs/compute_features_job.py

refresh-views: ## Refresh materialized views
	cd worker && python jobs/refresh_views_job.py

create-views: ## Create SQL views in database
	docker compose exec mysql mysql -u sports_user -psports_password sports_analytics < api/sql/views.sql

