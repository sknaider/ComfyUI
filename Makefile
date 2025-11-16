# ComfyUI Enterprise Edition - Makefile
# Quick commands for development and deployment

.PHONY: help install dev prod test clean docker k8s lint format

# Default target
.DEFAULT_GOAL := help

# Variables
PYTHON := python3
PIP := pip3
DOCKER := docker
DOCKER_COMPOSE := docker-compose
KUBECTL := kubectl

help: ## Show this help message
	@echo "ComfyUI Enterprise Edition - Available Commands:"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install all dependencies
	@echo "Installing ComfyUI Enterprise dependencies..."
	$(PIP) install -r requirements.txt
	$(PIP) install -r requirements-enterprise.txt
	@echo "✓ Dependencies installed"

install-dev: install ## Install dev dependencies
	@echo "Installing development dependencies..."
	$(PIP) install black ruff mypy pre-commit pytest pytest-cov pytest-asyncio
	@echo "✓ Dev dependencies installed"

dev: ## Run in development mode
	@echo "Starting ComfyUI Enterprise (Development)..."
	COMFY_ENV=development COMFY_DEBUG=true $(PYTHON) main_enterprise.py

prod: ## Run in production mode
	@echo "Starting ComfyUI Enterprise (Production)..."
	COMFY_ENV=production COMFY_DEBUG=false $(PYTHON) main_enterprise.py

test: ## Run tests
	@echo "Running tests..."
	pytest tests-unit/ -v --cov=enterprise --cov-report=html --cov-report=term

test-fast: ## Run tests without coverage
	@echo "Running tests (fast)..."
	pytest tests-unit/ -v

lint: ## Run linters
	@echo "Running linters..."
	ruff check enterprise/ tests-unit/
	@echo "✓ Linting complete"

format: ## Format code
	@echo "Formatting code..."
	black enterprise/ tests-unit/ main_enterprise.py
	ruff check --fix enterprise/ tests-unit/
	@echo "✓ Code formatted"

type-check: ## Run type checker
	@echo "Running type checker..."
	mypy enterprise/
	@echo "✓ Type checking complete"

clean: ## Clean temporary files
	@echo "Cleaning temporary files..."
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name .mypy_cache -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name htmlcov -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name ".coverage" -delete
	@echo "✓ Cleaned"

# Docker commands
docker-build: ## Build Docker image
	@echo "Building Docker image..."
	$(DOCKER) build -f Dockerfile.enterprise -t comfyui-enterprise:latest .
	@echo "✓ Docker image built"

docker-run: ## Run Docker container
	@echo "Running Docker container..."
	$(DOCKER) run -p 8188:8188 \
		-e COMFY_ENV=production \
		-e COMFY_JWT_SECRET=change-me \
		-v $(PWD)/models:/app/models \
		-v $(PWD)/input:/app/input \
		-v $(PWD)/output:/app/output \
		comfyui-enterprise:latest

docker-compose-up: ## Start all services with Docker Compose
	@echo "Starting Docker Compose services..."
	$(DOCKER_COMPOSE) -f docker-compose.enterprise.yml up -d
	@echo "✓ Services started"
	@echo "ComfyUI: http://localhost:8188"
	@echo "Grafana: http://localhost:3000"
	@echo "Prometheus: http://localhost:9090"

docker-compose-down: ## Stop all services
	@echo "Stopping Docker Compose services..."
	$(DOCKER_COMPOSE) -f docker-compose.enterprise.yml down
	@echo "✓ Services stopped"

docker-compose-logs: ## View Docker Compose logs
	$(DOCKER_COMPOSE) -f docker-compose.enterprise.yml logs -f

docker-compose-restart: ## Restart Docker Compose services
	$(DOCKER_COMPOSE) -f docker-compose.enterprise.yml restart

# Kubernetes commands
k8s-deploy: ## Deploy to Kubernetes
	@echo "Deploying to Kubernetes..."
	$(KUBECTL) apply -f config/kubernetes/
	@echo "✓ Deployed to Kubernetes"

k8s-delete: ## Delete from Kubernetes
	@echo "Deleting from Kubernetes..."
	$(KUBECTL) delete -f config/kubernetes/
	@echo "✓ Deleted from Kubernetes"

k8s-status: ## Check Kubernetes deployment status
	@echo "Checking Kubernetes status..."
	$(KUBECTL) get pods,svc,ingress -n comfyui-prod

k8s-logs: ## View Kubernetes logs
	$(KUBECTL) logs -f deployment/comfyui -n comfyui-prod

k8s-scale: ## Scale Kubernetes deployment (usage: make k8s-scale REPLICAS=5)
	$(KUBECTL) scale deployment/comfyui --replicas=$(REPLICAS) -n comfyui-prod

# Database commands
db-init: ## Initialize database
	@echo "Initializing database..."
	alembic upgrade head
	@echo "✓ Database initialized"

db-migrate: ## Create new migration
	@echo "Creating migration..."
	alembic revision --autogenerate -m "$(MSG)"
	@echo "✓ Migration created"

db-upgrade: ## Upgrade database
	@echo "Upgrading database..."
	alembic upgrade head
	@echo "✓ Database upgraded"

db-downgrade: ## Downgrade database
	@echo "Downgrading database..."
	alembic downgrade -1
	@echo "✓ Database downgraded"

# Pre-commit hooks
hooks-install: ## Install pre-commit hooks
	@echo "Installing pre-commit hooks..."
	pre-commit install
	@echo "✓ Pre-commit hooks installed"

hooks-run: ## Run pre-commit hooks
	@echo "Running pre-commit hooks..."
	pre-commit run --all-files
	@echo "✓ Pre-commit hooks executed"

# Health checks
health: ## Check application health
	@echo "Checking application health..."
	@curl -s http://localhost:8188/health | jq .
	@curl -s http://localhost:8188/ready | jq .

metrics: ## View metrics
	@echo "Fetching metrics..."
	@curl -s http://localhost:8188/metrics

# Development utilities
create-env: ## Create .env file from template
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "✓ Created .env file. Please edit it with your configuration."; \
	else \
		echo "✗ .env file already exists"; \
	fi

generate-secret: ## Generate random secret
	@echo "Generated secret:"
	@$(PYTHON) -c "import secrets; print(secrets.token_urlsafe(32))"

check-ports: ## Check if required ports are available
	@echo "Checking ports..."
	@echo -n "Port 8188 (ComfyUI): "
	@lsof -i :8188 > /dev/null 2>&1 && echo "IN USE" || echo "Available"
	@echo -n "Port 5432 (PostgreSQL): "
	@lsof -i :5432 > /dev/null 2>&1 && echo "IN USE" || echo "Available"
	@echo -n "Port 6379 (Redis): "
	@lsof -i :6379 > /dev/null 2>&1 && echo "IN USE" || echo "Available"
	@echo -n "Port 9090 (Prometheus): "
	@lsof -i :9090 > /dev/null 2>&1 && echo "IN USE" || echo "Available"
	@echo -n "Port 3000 (Grafana): "
	@lsof -i :3000 > /dev/null 2>&1 && echo "IN USE" || echo "Available"

# CI/CD
ci: lint test ## Run CI pipeline locally
	@echo "✓ CI pipeline complete"

# Quick start
quickstart: create-env install docker-compose-up ## Quick start (install + run)
	@echo ""
	@echo "✓ ComfyUI Enterprise is starting!"
	@echo "Please wait 60 seconds for all services to initialize..."
	@sleep 5
	@echo ""
	@echo "Access points:"
	@echo "  ComfyUI: http://localhost:8188"
	@echo "  Grafana: http://localhost:3000 (admin/admin)"
	@echo "  Prometheus: http://localhost:9090"
	@echo ""
	@echo "To view logs: make docker-compose-logs"
