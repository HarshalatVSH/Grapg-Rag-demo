PYTHON := python3
PIP := pip3

.PHONY: install dev api neo4j-up neo4j-down migrate seed \
        test test-unit test-integration test-cov \
        lint format check build up down logs clean \
        frontend-install frontend-dev frontend-build

# ── Local Dev ─────────────────────────────────────────────────────────────────
install:
	$(PIP) install -e ".[dev]"
	pre-commit install

dev:
	docker compose -f infra/docker-compose.yml up --build

api:
	uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --reload

# ── Database & Graph ──────────────────────────────────────────────────────────
neo4j-up:
	docker compose -f infra/docker-compose.yml up -d neo4j

neo4j-down:
	docker compose -f infra/docker-compose.yml stop neo4j

migrate:
	$(PYTHON) scripts/validate_schema.py

seed:
	$(PYTHON) scripts/seed_graph.py

# ── Ingestion ─────────────────────────────────────────────────────────────────
ingest:
	$(PYTHON) scripts/run_ingestion.py --file $(FILE)

# ── Testing ───────────────────────────────────────────────────────────────────
test:
	pytest

test-unit:
	pytest tests/unit

test-integration:
	pytest tests/integration

test-cov:
	pytest --cov=src --cov-report=html --cov-report=term-missing

# ── Code Quality ──────────────────────────────────────────────────────────────
lint:
	ruff check src tests
	mypy src

format:
	black src tests
	ruff check --fix src tests

check:
	black --check src tests
	ruff check src tests
	mypy src

# ── Docker ────────────────────────────────────────────────────────────────────
build:
	docker compose -f infra/docker-compose.yml build

up:
	docker compose -f infra/docker-compose.yml up -d

down:
	docker compose -f infra/docker-compose.yml down

logs:
	docker compose -f infra/docker-compose.yml logs -f $(service)

# ── Frontend ──────────────────────────────────────────────────────────────────
frontend-install:
	cd frontend && npm install

frontend-dev:
	cd frontend && npm run dev

frontend-build:
	cd frontend && npm run build

# ── Utilities ─────────────────────────────────────────────────────────────────
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	rm -rf htmlcov .coverage coverage.xml dist build
