# PMS Graph RAG — Billing & AR Recovery

A system that turns your dental practice's claims history into a **knowledge graph**, then lets you ask plain-English questions like:

- *"Why was claim C001 denied and how do I fix it?"*
- *"Which claims this week are likely to be denied before I even submit them?"*
- *"What is the fastest resolution path for a PR-96 denial from Aetna?"*

It uses **Neo4j** (a graph database) to store the full lifecycle of every claim, and **Claude AI** (by Anthropic) to read that graph and answer your questions.

---

## Table of Contents

1. [What This System Does](#1-what-this-system-does)
2. [How It Works — Plain English](#2-how-it-works--plain-english)
3. [What You Need Before Starting](#3-what-you-need-before-starting)
4. [Project Structure](#4-project-structure)
5. [Step-by-Step Setup](#5-step-by-step-setup)
6. [Running the Project](#6-running-the-project)
7. [Testing It Works](#7-testing-it-works)
8. [The Two UIs](#8-the-two-uis)
9. [Loading Your Own Data](#9-loading-your-own-data)
10. [Asking Questions (RAG Queries)](#10-asking-questions-rag-queries)
11. [API Endpoint Reference](#11-api-endpoint-reference)
12. [Understanding the Graph Database](#12-understanding-the-graph-database)
13. [Environment Variables Reference](#13-environment-variables-reference)
14. [Common Errors and Fixes](#14-common-errors-and-fixes)
15. [How to Run Tests](#15-how-to-run-tests)
16. [Architecture Deep Dive](#16-architecture-deep-dive)

---

## 1. What This System Does

In dental billing, claims go through a journey:

```
Submitted → Adjudicated → Denied → Resubmitted → Paid
```

This system:

- **Ingests** claims data from 835 EDI remittance files (the standard electronic format insurers send back) and PDF Explanation of Benefits (EOB) documents
- **Builds a graph** in Neo4j where every claim, payer, denial code, and resubmission is a node connected by edges
- **Answers questions** using Claude AI — the AI reads the graph and gives you actionable answers
- **Predicts risk** before submission by comparing a new claim against historical denial patterns
- **Writes results back** to your Practice Management System (PMS) via API

---

## 2. How It Works — Plain English

Think of the graph database like a giant web of connected sticky notes:

- One sticky note = one **Claim** (with its procedure codes, amount, payer, date)
- Another sticky note = the **Payer** (Aetna, Cigna, etc.)
- Another = the **Denial Code** (PR-96 = "non-covered charge")
- Arrows connect them: *"Claim C001 was denied with PR-96"*, *"PR-96 is resolved by adding a narrative"*

When you ask a question, the system:
1. Figures out which part of the graph is relevant to your question
2. Pulls that subgraph out as context
3. Sends it to Claude along with your question
4. Claude reads the actual claims data and gives you a grounded answer

This is called **Graph RAG** — Retrieval-Augmented Generation using a graph database.

---

## 3. What You Need Before Starting

### Required Software

| Software | Why | Install Link |
|---|---|---|
| **Python 3.11+** | The backend is written in Python | [python.org/downloads](https://www.python.org/downloads/) |
| **Docker Desktop** | Runs Neo4j and Redis without manual setup | [docs.docker.com/get-docker](https://docs.docker.com/get-docker/) |
| **Git** | Already done — you have the repo | — |

### Required Accounts / Keys

| What | Why | Where to get it |
|---|---|---|
| **Anthropic API Key** | Powers the AI (Claude) that answers questions | [console.anthropic.com](https://console.anthropic.com/) |

### Check Your Setup

Open a terminal and run:

```bash
python3 --version
# should print: Python 3.11.x or higher

docker --version
# should print: Docker version 24.x or higher

docker compose version
# should print: Docker Compose version v2.x or higher
```

If any of these fail, install the missing software before continuing.

---

## 4. Project Structure

```
PMS-Graph-Rag/
│
├── src/                        ← All application code
│   ├── core/                   ← Shared config, models, constants
│   ├── ingestion/              ← Parses 835 EDI files and PDFs
│   ├── graph/                  ← All Neo4j database operations
│   ├── rag/                    ← AI question-answering engine
│   └── api/                    ← REST API (FastAPI)
│
├── infra/                      ← Docker configuration
│   ├── docker-compose.yml      ← Defines all services
│   └── docker/                 ← Dockerfiles
│
├── scripts/                    ← One-off utility scripts
│   ├── seed_graph.py           ← Load sample data
│   └── validate_schema.py      ← Apply DB constraints
│
├── tests/                      ← Automated tests
├── docs/                       ← Architecture documentation
│
├── .env.example                ← Template for your secrets
├── Makefile                    ← Shortcut commands (make up, make test, etc.)
├── pyproject.toml              ← Python package definition and dependencies
└── README.md                   ← This file
```

---

## 5. Step-by-Step Setup

### Step 1 — Clone the repository (if you haven't already)

```bash
git clone <repository-url>
cd PMS-Graph-Rag
```

### Step 2 — Create your environment file

```bash
cp .env.example .env
```

Now open `.env` in any text editor and fill in these two required values:

```
NEO4J_PASSWORD=devpassword
ANTHROPIC_API_KEY=sk-ant-your-actual-key-here
```

> **What is NEO4J_PASSWORD?**
> This is the password you choose for the local Neo4j database. For local development, anything works — e.g. `devpassword`. It is never sent anywhere.
>
> **What is ANTHROPIC_API_KEY?**
> This is your personal key from Anthropic that lets the system call Claude. Get one free at [console.anthropic.com](https://console.anthropic.com/).

### Step 3 — Install Python dependencies

```bash
make install
```

This installs all Python packages listed in `pyproject.toml` and sets up pre-commit hooks for code quality.

> If `make` is not available on Windows, run: `pip install -e ".[dev]"` directly.

### Step 4 — Start Docker Desktop

Open Docker Desktop on your machine and wait until it shows **"Docker Desktop is running"** in the menu bar / system tray. Then continue.

---

## 6. Running the Project

### Start everything with one command

```bash
make up
```

This starts four services in Docker:

| Service | What it does | Port |
|---|---|---|
| **neo4j** | Graph database | 7474 (browser), 7687 (app) |
| **redis** | Caches AI responses | 6379 |
| **api** | REST API server | 8000 |
| **ingestion-worker** | Watches for new EDI files | — |

Wait about 30 seconds for Neo4j to fully start, then:

### Apply the database schema

```bash
make migrate
```

This creates the uniqueness constraints and indexes in Neo4j (like setting up tables in a regular database).

### Load sample data

```bash
make seed
```

This loads 2 sample claims (`C001`, `C002`) and a sample denial into Neo4j so you have something to explore immediately.

### Verify everything is running

```bash
docker compose -f infra/docker-compose.yml ps
```

You should see all four services with status `running` or `healthy`.

---

## 7. Testing It Works

Open a new terminal and run:

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{"status": "ok"}
```

If you see this, the API is up and connected. Now open your browser.

---

## 8. The Two UIs

### UI 1 — API Explorer (Swagger)

**URL:** `http://localhost:8000/docs`

This is an interactive web interface where you can test every API endpoint by clicking buttons and filling in forms — no code required.

How to use it:
1. Open `http://localhost:8000/docs` in your browser
2. Click any endpoint (e.g. `GET /claims/{claim_id}`)
3. Click **"Try it out"**
4. Fill in the parameters (e.g. `claim_id = C001`)
5. Click **"Execute"**
6. See the response below

![Swagger UI is available at /docs]

### UI 2 — Neo4j Browser (Graph Visualizer)

**URL:** `http://localhost:7474`

This is a visual interface for the graph database. You can see claims, payers, and denial codes as connected bubbles.

**Login:**
- Username: `neo4j`
- Password: `devpassword` (whatever you set in `.env`)

**Try these queries after seeding:**

See all nodes:
```cypher
MATCH (n) RETURN n LIMIT 50
```

See all claims and their denial codes:
```cypher
MATCH (c:Claim)-[r:DENIED_WITH]->(d:DenialCode)
RETURN c, r, d
```

See the full lifecycle of claim C001:
```cypher
MATCH path = (c:Claim {claim_id: "C001"})-[*0..5]-()
RETURN path
```

---

## 9. Loading Your Own Data

### Option A — 835 EDI File (Electronic Remittance)

835 files are what insurance companies send back after adjudicating your claims. They end in `.edi` or `.835`.

```bash
make ingest FILE=path/to/your/remittance.edi
```

Example:
```bash
make ingest FILE=/Downloads/aetna_remittance_2026.edi
```

### Option B — Drop files automatically

Copy your EDI files into the `data/incoming/` folder. The ingestion worker container watches this folder and processes new files automatically.

```bash
mkdir -p data/incoming
cp your_file.edi data/incoming/
```

### Option C — PDF EOBs

PDF EOB ingestion uses `src/ingestion/eob/pdf_extractor.py` — this module is scaffolded and ready for implementation.

---

## 10. Asking Questions (RAG Queries)

### Via Swagger UI

1. Go to `http://localhost:8000/docs`
2. Find `POST /rag/query`
3. Click **"Try it out"**
4. Enter your question in the request body:
```json
{
  "question": "Why was claim C001 denied and what should I do?"
}
```
5. Click **Execute**

### Via curl

```bash
curl -X POST http://localhost:8000/rag/query \
  -H "Content-Type: application/json" \
  -d '{"question": "Show me all claims denied for PR-96 and the fastest resolution path."}'
```

### Via Python

```python
import httpx

response = httpx.post(
    "http://localhost:8000/rag/query",
    json={"question": "Which claims are at risk of denial this week?"}
)
print(response.json()["answer"])
```

> **Note:** The RAG query endpoint requires `src/rag/retriever/graph_retriever.py` to be fully implemented. The scaffold is in place — the `retrieve()` method needs the Cypher query logic added.

---

## 11. API Endpoint Reference

| Method | Endpoint | What it does |
|---|---|---|
| `GET` | `/health` | Check if the API is running |
| `GET` | `/ready` | Check if Neo4j is reachable |
| `GET` | `/claims/{claim_id}` | Get a single claim by ID |
| `GET` | `/claims/{claim_id}/lifecycle` | Full lifecycle graph traversal for a claim |
| `GET` | `/denials/patterns?payer_id=AETNA` | Denial count breakdown by CARC/RARC code |
| `GET` | `/denials/at-risk?procedure_code=D4341` | Claims at risk based on historical denials |
| `GET` | `/resubmissions/outcomes` | Resubmission success rates by payer |
| `POST` | `/eob/upload` | Upload an 835 EDI or PDF EOB file |
| `POST` | `/rag/query` | Ask a natural language question |

Full interactive docs at `http://localhost:8000/docs`.

---

## 12. Understanding the Graph Database

The graph has five types of **nodes** (things) connected by **edges** (relationships):

### Nodes

| Node | Represents | Example |
|---|---|---|
| `Claim` | A single insurance claim | Claim C001 for procedure D4341, billed $250 to Aetna |
| `Payer` | An insurance company | Aetna, Cigna, Delta Dental |
| `DenialCode` | A CARC or RARC denial reason | PR-96 = "Non-covered charge" |
| `EOB` | Explanation of Benefits document | The remittance showing $100 paid, $150 adjusted |
| `Resubmission` | A corrected resubmission attempt | Corrected claim sent on 2026-02-01 with added narrative |

### Edges (Relationships)

| Relationship | Meaning |
|---|---|
| `Claim -[DENIED_WITH]-> DenialCode` | This claim was denied with this reason |
| `DenialCode -[RESOLVED_BY]-> Payer` | Historical resolution path for this code with this payer |
| `Claim -[RESUBMITTED_AS]-> Resubmission` | This claim was corrected and resubmitted |
| `Claim -[HAS_EOB]-> EOB` | The remittance document for this claim |

### Common CARC Codes You'll See

| Code | Meaning | Common Fix |
|---|---|---|
| `CO-45` | Exceeds contracted fee | Contractual adjustment — no action needed |
| `PR-96` | Non-covered charge | Verify patient benefits before service |
| `PR-119` | Benefit maximum reached | Check patient's annual maximum |
| `CO-4` | Inconsistent modifier | Correct the procedure modifier |
| `CO-11` | Diagnosis inconsistent with procedure | Update diagnosis code |

---

## 13. Environment Variables Reference

All variables live in your `.env` file. Copy from `.env.example` to get started.

| Variable | Required | Default | Description |
|---|---|---|---|
| `NEO4J_URI` | No | `bolt://localhost:7687` | Neo4j connection string |
| `NEO4J_USERNAME` | No | `neo4j` | Neo4j username |
| `NEO4J_PASSWORD` | **Yes** | — | Neo4j password you choose |
| `NEO4J_DATABASE` | No | `billing` | Neo4j database name |
| `ANTHROPIC_API_KEY` | **Yes** | — | Your Anthropic API key |
| `LLM_MODEL` | No | `claude-sonnet-4-6` | Claude model to use |
| `LLM_MAX_TOKENS` | No | `4096` | Max tokens in AI response |
| `PMS_API_BASE_URL` | No | — | Your PMS system's API URL |
| `PMS_API_KEY` | No | — | Your PMS system's API key |
| `API_PORT` | No | `8000` | Port the API listens on |
| `API_ENV` | No | `development` | `development`, `staging`, or `production` |
| `REDIS_URL` | No | `redis://localhost:6379` | Redis connection string |
| `LOG_LEVEL` | No | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `LOG_FORMAT` | No | `json` | `json` (production) or `text` (local dev) |

---

## 14. Common Errors and Fixes

### "Connection refused" on port 8000

The API container is not running. Run:
```bash
make up
docker compose -f infra/docker-compose.yml logs api
```

### "Neo4j unavailable" or health check failing

Neo4j takes 20–30 seconds to start. Wait and retry. Check its logs:
```bash
docker compose -f infra/docker-compose.yml logs neo4j
```

### "Authentication failed" in Neo4j Browser

Your `.env` password doesn't match what Docker started Neo4j with. Run:
```bash
make down
docker volume rm pms-graph-rag_neo4j_data
make up
```
This resets the Neo4j data volume so it picks up your new password.

### `make: command not found` (Windows)

Install [Make for Windows](https://gnuwin32.sourceforge.net/packages/make.htm) or run the underlying commands directly. For example, instead of `make up`, run:
```bash
docker compose -f infra/docker-compose.yml up -d
```

### `ModuleNotFoundError: No module named 'src'`

You haven't installed the package in editable mode. Run:
```bash
pip install -e ".[dev]"
```

### Docker Desktop not running

Open Docker Desktop from your Applications folder and wait for it to show the green "running" status before running `make up`.

---

## 15. How to Run Tests

### Unit tests (no Docker required)

```bash
make test-unit
```

These test individual functions in isolation using mocks. Safe to run anytime.

### Integration tests (requires Docker stack running)

```bash
make up          # ensure stack is running first
make test-integration
```

### All tests with coverage report

```bash
make test-cov
```

Opens an HTML coverage report in `htmlcov/index.html`.

### Run a single test file

```bash
pytest tests/unit/graph/test_graph_builder.py -v
```

### Run a single test by name

```bash
pytest tests/unit/rag/test_engine.py::test_query_calls_retriever_and_llm -v
```

---

## 16. Architecture Deep Dive

### How data moves through the system

```
835 EDI file or PDF EOB
        │
        ▼
src/ingestion/              Parse the file into structured Python objects
        │                   (Claim, EOB, Denial domain models)
        ▼
src/graph/graph_builder.py  Write those objects into Neo4j as nodes + edges
        │
        ▼
Neo4j Database              The graph is now queryable
        │
        ├────────────────────────────────────────┐
        ▼                                        ▼
src/rag/                                  src/api/
  graph_retriever.py                      FastAPI routes
  → fetch relevant subgraph               /claims, /denials,
  context_builder.py                      /resubmissions, /rag
  → format as text
  anthropic_client.py
  → send to Claude
  → return answer
                                                 │
                                                 ▼
                                    src/ingestion/pms/write_back.py
                                    Push resolved status back to PMS
```

### The four layers (and why they're separated)

| Layer | Location | Rule |
|---|---|---|
| **Core** | `src/core/` | No dependencies on other layers. Config, models, exceptions live here. |
| **Graph** | `src/graph/` | Only imports from `core`. Owns all Neo4j logic. |
| **Ingestion** | `src/ingestion/` | Only imports from `core`. Produces domain models, never writes to graph directly. |
| **RAG** | `src/rag/` | Imports `core` and `graph`. Never touches ingestion or API. |
| **API** | `src/api/` | Imports `core`, `graph`, `rag`. The only layer users talk to. |

This means you can swap Neo4j for a different graph DB by only changing `src/graph/` — nothing else needs to change.

### Key files to know

| File | What to touch when... |
|---|---|
| `src/core/config.py` | Adding a new environment variable |
| `src/core/models/` | Changing what a Claim, Payer, or EOB looks like |
| `src/graph/schema/constraints.py` | Adding a new node type to the graph |
| `src/ingestion/edi/parser_835.py` | Implementing or fixing EDI parsing |
| `src/rag/retriever/graph_retriever.py` | Improving what context gets sent to Claude |
| `src/rag/llm/prompt_templates/` | Tuning how Claude responds |
| `src/api/routers/` | Adding a new API endpoint |

### Docker services explained

```
┌─────────────────────────────────────────────────────────┐
│  Your Machine                                           │
│                                                         │
│  ┌───────────┐   ┌─────────────────┐   ┌───────────┐  │
│  │   neo4j   │   │      api        │   │   redis   │  │
│  │           │   │   (FastAPI)     │   │  (cache)  │  │
│  │  :7474    │◄──│   :8000         │──►│  :6379    │  │
│  │  :7687    │   │                 │   │           │  │
│  └───────────┘   └─────────────────┘   └───────────┘  │
│                                                         │
│  ┌──────────────────────┐                               │
│  │  ingestion-worker    │                               │
│  │  (watches /data/     │                               │
│  │   incoming)          │                               │
│  └──────────────────────┘                               │
└─────────────────────────────────────────────────────────┘
```

---

## Quick Reference Card

```bash
# First time setup
cp .env.example .env && nano .env    # add NEO4J_PASSWORD and ANTHROPIC_API_KEY
make install                          # install Python deps
make up                               # start all Docker services
make migrate                          # set up database schema
make seed                             # load sample data

# Daily use
make up                               # start everything
make down                             # stop everything
make logs                             # view logs

# Explore
open http://localhost:8000/docs       # API explorer
open http://localhost:7474            # Neo4j graph browser

# Development
make test-unit                        # run unit tests
make lint                             # check code quality
make format                           # auto-fix formatting
make ingest FILE=my_file.edi          # load real data
```
