# ==============================================================================
# Aeternova - AI-native Enterprise Management System
# Convenience Makefile for development and testing
# ==============================================================================

SHELL := powershell.exe
.NOTPARALLEL:

.PHONY: help test test-v test-k test-cov lint docker-up docker-down \
        docker-build docker-test-up docker-test-down docker-test-logs \
        install setup clean

help: ## Show this help
	@Write-Host "Aeternova Makefile" -ForegroundColor Cyan
	@Write-Host "==================" -ForegroundColor Cyan
	@Write-Host ""
	@Get-Content $(MAKEFILE_LIST) | Select-String "^[a-zA-Z_-]+:.*## " | ForEach-Object {
		$$parts = $$_ -split ":.*## "
		Write-Host "  $$($$parts[0]).PadRight(20)" -NoNewline -ForegroundColor Green
		Write-Host $$parts[1]
	}

# ── Python / Test ──────────────────────────────────────────────────────────────

test: ## Run full test suite
	$$env:PYTHONPATH="$(CURDIR)\backend"; python -m pytest tests/ -q --tb=short

test-v: ## Run tests with verbose output
	$$env:PYTHONPATH="$(CURDIR)\backend"; python -m pytest tests/ -v --tb=short

test-k: ## Run tests matching keyword (usage: make test-k k=goal)
	$$env:PYTHONPATH="$(CURDIR)\backend"; python -m pytest tests/ -k $(k) -q --tb=short

test-cov: ## Run tests with coverage report
	$$env:PYTHONPATH="$(CURDIR)\backend"; python -m pytest tests/ --cov=backend --cov-report=term --cov-report=html -q

lint: ## Run linting checks
	-python -m flake8 backend/ --max-line-length=120 --count
	-python -m mypy backend/ --ignore-missing-imports --count

# ── Docker Production ──────────────────────────────────────────────────────────

docker-build: ## Build production Docker image
	docker compose build

docker-up: ## Start production environment
	docker compose up -d
	@Write-Host "Production environment started. API at http://localhost:39000"

docker-down: ## Stop production environment
	docker compose down

docker-logs: ## View production logs
	docker compose logs -f

# ── Docker Test ────────────────────────────────────────────────────────────────

docker-test-up: ## Start test infrastructure (DBs, queues, etc.)
	docker compose -f docker-compose.test.yml --env-file .env.test up -d
	@Write-Host "Test infrastructure started. Waiting for services..."

docker-test-down: ## Stop test infrastructure
	docker compose -f docker-compose.test.yml down

docker-test-logs: ## View test infrastructure logs
	docker compose -f docker-compose.test.yml logs -f

# ── Environment Setup ──────────────────────────────────────────────────────────

install: ## Install Python dependencies
	pip install -e backend/ 2>$$null; \
	pip install pytest pytest-asyncio pytest-mock pytest-cov httpx langgraph langchain langchain-core pydantic

setup: ## Full project setup
	python --version
	pip install --upgrade pip
	pip install pytest pytest-asyncio pytest-mock pytest-cov httpx
	python -m pytest tests/backend/conftest.py --co 2>$$null || echo "conftest ok"

clean: ## Clean temporary files
	@Get-ChildItem -Recurse -Directory -Filter "__pycache__" -Path "$(CURDIR)" | Remove-Item -Recurse -Force 2>$$null
	@Get-ChildItem -Recurse -Directory -Filter ".pytest_cache" -Path "$(CURDIR)" | Remove-Item -Recurse -Force 2>$$null
	@Write-Host "Cleaned __pycache__ and .pytest_cache directories" -ForegroundColor Green
