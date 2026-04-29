# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

PMS-Graph-Rag — a Billing & AR Recovery system that maps dental claim lifecycles (submission → adjudication → denial → resubmission → payment) as a Neo4j knowledge graph, then uses Graph RAG with Claude to answer billing questions, predict denials, and recommend resubmission paths.

## Commands

```bash
# Backend setup
make install          # pip install -e ".[dev]" + pre-commit install
make up               # docker compose up -d (neo4j + redis + api + ingestion-worker)
make api              # uvicorn hot-reload without Docker (Neo4j must already be running)
make neo4j-up         # start only Neo4j container
make migrate          # apply graph constraints + indexes
make seed             # load 25 dummy claims into Neo4j

# Frontend (React + Vite — runs separately on :5173)
make frontend-install # npm install in frontend/
make frontend-dev     # npm run dev — hot-reload UI at http://localhost:5173

# Ingestion
make ingest FILE=path/to/file.edi

# Tests
make test-unit        # unit tests only (no Docker required)
make test-integration # integration tests (requires docker stack)
make test-cov         # coverage report

# Code quality
make lint             # ruff + mypy
make format           # black + ruff --fix
make check            # CI-style check (no auto-fix)

# Cleanup
make clean
```

## Frontend

React 18 + TypeScript + Vite + Tailwind CSS in `frontend/`. Communicates directly with FastAPI on `http://localhost:8000` (CORS enabled). Five pages:

| Page | Route | Purpose |
|---|---|---|
| Dashboard | `/dashboard` | KPI cards, status chart, top denial codes, recent claims |
| Claims | `/claims` | Filterable/paginated claims table with status, payer, procedure code filters |
| Claim Detail | `/claims/:id` | Timeline, denial details, resolution paths, EOB summary, AI button |
| Submit Claim | `/submit` | Form with ADA code search, payer dropdown, amount, date |
| AI Assistant | `/chat` | RAG chat interface with suggested questions |

Key frontend files: `frontend/src/api/client.ts` (all API calls), `frontend/src/constants/adaCodes.ts` (31 ADA codes + payer list), `frontend/src/types/index.ts` (shared TypeScript types).

## Architecture

### Layer dependency rule (strict — no upward imports)
```
core  ←  ingestion
core  ←  graph
core  ←  rag  ←  graph
core  ←  api  ←  graph, rag
```
`api` never imports `ingestion`. `graph` never imports `rag`.

### src/core/
Shared foundation: `config.py` (Pydantic Settings from `.env`), `logging.py` (structlog), `exceptions.py` (custom hierarchy), `constants.py` (CARC/RARC tables, `ClaimStatus` enum), `models/` (Pydantic domain models: Claim, Payer, DenialCode, EOB, Resubmission).

### src/graph/
All Neo4j interaction. `connection.py` manages the async driver singleton. `schema/` holds Cypher constraint and index definitions (applied via `make migrate`). `nodes/` and `edges/` are thin Cypher CRUD modules. `queries/` contains read-only Cypher for claim lifecycle traversal, denial pattern aggregation, and resubmission outcome tracking. `graph_builder.py` is the single orchestration point that ingestion calls to write domain models into the graph.

### src/ingestion/
All data intake. `edi/parser_835.py` parses X12 835 EDI remittance files into EOB models. `eob/pdf_extractor.py` handles PDF EOBs. `pms/` contains the async HTTP client for PMS API reads and `write_back.py` for pushing resolved claim status back. `pipeline.py` orchestrates a full file ingestion run.

### src/rag/
Graph RAG engine. `engine.py` is the entry point: calls `retriever/graph_retriever.py` to fetch a relevant subgraph, `retriever/context_builder.py` to serialize it, then `llm/anthropic_client.py` to call Claude. Prompt templates live in `llm/prompt_templates/`. `cache/response_cache.py` caches LLM responses in Redis by SHA-256 of question+context.

### src/api/
FastAPI app. `main.py` registers routers and manages the Neo4j driver lifespan. CORS is enabled for `localhost:5173` and `localhost:3000`. Routers: `claims` (GET list with filters, POST create, GET detail with full subgraph), `denials`, `resubmissions`, `eob`, `rag`, `stats` (dashboard KPIs). `dependencies.py` provides `get_neo4j()` and `get_database()` injectors used across all routers.

### src/rag/retriever/graph_retriever.py
Intent detection via regex patterns. Dispatches to six targeted Cypher queries: claim lookup (by ID), procedure analysis (by ADA code), payer analysis (by name), denial code analysis (by CARC/RARC code), at-risk claims, and denial patterns/overview fallback.

## Graph Schema

See `docs/graph-schema.md`. Key nodes: `Claim`, `Payer`, `DenialCode`, `EOB`, `Resubmission`. Key edges: `DENIED_WITH`, `RESOLVED_BY`, `RESUBMITTED_AS`, `HAS_EOB`.

## Key Files

| File | Purpose |
|---|---|
| `src/core/config.py` | All env-based config — touch this first when adding new settings |
| `src/graph/connection.py` | Neo4j driver lifecycle — blocks API and ingestion startup |
| `src/graph/graph_builder.py` | Bridge between ingestion and graph — all writes go through here |
| `src/ingestion/edi/parser_835.py` | Core 835 parser — primary data entry point |
| `src/rag/engine.py` | RAG orchestration — retrieval + Claude generation |
| `src/rag/retriever/graph_retriever.py` | Intent detection + 6 Cypher queries for RAG context |
| `src/api/main.py` | FastAPI factory and router registration |
| `src/api/routers/stats.py` | Dashboard KPIs — total claims, denial rate, top codes |
| `frontend/src/api/client.ts` | All frontend ↔ backend API calls |
| `scripts/seed_graph.py` | 25 claims, 5 payers, 8 denial codes, 5 resubmissions, RESOLVED_BY edges |

## Environment

Copy `.env.example` to `.env` and fill in values before running. Required: `NEO4J_PASSWORD`, `ANTHROPIC_API_KEY`. For local dev the `docker-compose.override.yml` sets `NEO4J_AUTH=neo4j/devpassword` automatically.
