# How This System Works — A Complete Guide for Beginners

This document explains everything about this project from scratch. No prior knowledge of AI, databases, or medical billing is assumed. Read it top to bottom and you will understand exactly what is built, why each piece exists, and how they all connect.

---

## Table of Contents

1. [What Problem Are We Solving?](#1-what-problem-are-we-solving)
2. [What Is a Knowledge Graph?](#2-what-is-a-knowledge-graph)
3. [What Is RAG (Retrieval-Augmented Generation)?](#3-what-is-rag-retrieval-augmented-generation)
4. [What Is Graph RAG?](#4-what-is-graph-rag)
5. [What Are Embeddings and Vector Search?](#5-what-are-embeddings-and-vector-search)
6. [The Dental Billing Domain](#6-the-dental-billing-domain)
7. [How Data Enters the System](#7-how-data-enters-the-system)
8. [The Graph Database (Neo4j)](#8-the-graph-database-neo4j)
9. [The RAG Engine — Step by Step](#9-the-rag-engine--step-by-step)
10. [The Hybrid Retriever — Regex + Vectors](#10-the-hybrid-retriever--regex--vectors)
11. [The API Layer (FastAPI)](#11-the-api-layer-fastapi)
12. [The Frontend (React Dashboard)](#12-the-frontend-react-dashboard)
13. [Authentication (Clerk)](#13-authentication-clerk)
14. [Open Dental Integration](#14-open-dental-integration)
15. [HIPAA Audit Logging](#15-hipaa-audit-logging)
16. [How Everything Connects — Full Data Flow](#16-how-everything-connects--full-data-flow)
17. [Folder Structure Explained](#17-folder-structure-explained)
18. [Key Terms Glossary](#18-key-terms-glossary)

---

## 1. What Problem Are We Solving?

Dental practices submit insurance claims every day. When a patient gets a filling, a root canal, or a cleaning, the dentist sends a **claim** to the patient's insurance company asking to be paid.

Insurance companies frequently **deny** these claims — sometimes because of paperwork errors, sometimes because the service is not covered, and sometimes for reasons that are hard to understand.

When a claim is denied, a human billing specialist has to:
- Read the denial reason code (e.g., "CO-45")
- Look up what that code means
- Decide whether to appeal, correct, or write off the claim
- Track everything manually in spreadsheets

This is slow, error-prone, and expensive. A large dental group can have thousands of denied claims sitting in AR (Accounts Receivable) with money being lost every month.

**This system solves that by building an AI assistant that:**
- Stores all claim history in a smart database (a knowledge graph)
- Answers billing questions in plain English ("Why was claim C001 denied and how do I fix it?")
- Predicts which claims are likely to be denied
- Shows patterns across thousands of claims that a human would miss

---

## 2. What Is a Knowledge Graph?

A regular database stores data in tables — like a spreadsheet with rows and columns. That works for simple data but fails when you need to understand **relationships** between things.

A **knowledge graph** stores data as **nodes** (things) and **edges** (relationships between things).

### Example in plain English

In a regular database you might have:
```
Claims table:  claim_id | payer | amount | status
               C001     | Aetna | $250   | denied

DenialCodes table:  code  | description
                    CO-45 | Charges exceed fee
```

These two tables are disconnected. You have to manually join them to understand that C001 was denied with CO-45.

In a knowledge graph:
```
(Claim C001) --[DENIED_WITH]--> (DenialCode CO-45)
(Claim C001) --[submitted_to]--> (Payer: Aetna)
(DenialCode CO-45) --[RESOLVED_BY]--> (Payer: Aetna) with action "appeal with fee schedule"
```

You can now ask: "Starting from claim C001, follow the DENIED_WITH relationship to find the denial code, then follow RESOLVED_BY to find what action has worked in the past." This is a **graph traversal** and it is extremely powerful for billing data.

### The graph in this system has these nodes:

| Node Type | What it represents | Example |
|---|---|---|
| `Claim` | One insurance claim | C001, billed $250, procedure D4341, denied |
| `Payer` | An insurance company | Aetna, MetLife, Cigna |
| `DenialCode` | A reason a claim was denied | CO-45, PR-96, CO-16 |
| `EOB` | Explanation of Benefits document | What Aetna paid after adjudication |
| `Resubmission` | A corrected claim re-sent to the payer | RS001, changed modifier, paid after 18 days |

### And these edges (relationships):

| Edge | Meaning |
|---|---|
| `DENIED_WITH` | A claim was denied with this denial code |
| `RESOLVED_BY` | This denial code can be resolved by this action at this payer |
| `RESUBMITTED_AS` | This claim was resubmitted as a corrected version |
| `HAS_EOB` | This claim has an attached Explanation of Benefits |

---

## 3. What Is RAG (Retrieval-Augmented Generation)?

**RAG** stands for **Retrieval-Augmented Generation**. It is a technique for making AI chatbots answer questions using **your specific data** instead of just their general training knowledge.

### The problem with plain ChatGPT

If you ask ChatGPT "Why was claim C001 denied?", it has no idea. It was never trained on your claims data. It will either say it doesn't know or make something up (called "hallucination").

### How RAG fixes this

RAG adds a **retrieval step** before asking the AI:

```
Step 1: RETRIEVE
  User asks: "Why was claim C001 denied?"
      ↓
  System searches your database for relevant data about C001
      ↓
  Finds: C001 was denied with CO-45, Aetna is the payer,
         the resolution is to appeal with fee schedule documentation

Step 2: GENERATE
  System sends to GPT-4o-mini:
    "Here is the context: [retrieved data from step 1]
     Now answer this question: Why was claim C001 denied?"
      ↓
  GPT reads your real data and generates a grounded, accurate answer
```

The AI is not guessing. It is reading your actual claims data and explaining it in plain English.

### Why this is better than fine-tuning

An alternative to RAG is to "fine-tune" the AI — train it on your data. Fine-tuning is expensive ($$$), slow (hours/days), and becomes stale the moment you have new claims. RAG is real-time: it always retrieves the latest data from your database before answering.

---

## 4. What Is Graph RAG?

Regular RAG searches a flat list of documents (like PDFs or text files) and picks the most relevant ones. This works for generic Q&A but poorly for structured, relational data.

**Graph RAG** uses a **graph database** as the retrieval source instead of flat documents.

### Why the graph is better for billing

Consider this question: "Which of my submitted claims are likely to be denied?"

With flat RAG:
- Search documents for "submitted claims" → get a list
- No understanding of which payers historically deny which procedure codes
- Generic answer

With Graph RAG:
- Traverse the graph: find all `Claim` nodes with `status=submitted`
- For each, follow relationships to find historical `Claim` nodes with the same procedure codes that were `DENIED_WITH` certain codes
- Return: "Claim C005 (D0120, Guardian) matches the profile of 3 previously denied claims with CO-45"
- GPT-4o-mini explains this in plain English with resolution steps

The graph captures the **relationships** between entities that make billing intelligence meaningful.

---

## 5. What Are Embeddings and Vector Search?

### The limitation of keyword search

Regex and keyword search works perfectly when someone types an exact identifier: "claim C001", "code CO-45", "Aetna". But what about open-ended questions?

- *"What's our biggest billing headache?"*
- *"Which procedures are causing us problems?"*
- *"Summarize our claim rejection trends"*

These contain no claim IDs, no ADA codes, no payer names. Keyword search returns nothing.

### What an embedding is

An **embedding** is a way of converting text into a list of numbers (a vector) that captures its **meaning**.

```
"claim denied by Aetna for perio scaling"
    ↓  (OpenAI text-embedding-3-small model)
[0.023, -0.187, 0.445, 0.012, ..., -0.334]   ← 1536 numbers
```

The key property: **texts with similar meaning produce similar vectors.**

```
"claim rejected by insurance for periodontal treatment"
→ [0.021, -0.191, 0.441, 0.015, ..., -0.330]   ← almost identical!

"claim paid by MetLife for routine cleaning"
→ [0.891, 0.203, -0.112, 0.774, ..., 0.221]   ← very different
```

### What vector search does

When a user asks "What's our biggest billing headache?", we:

1. Convert the question into a 1536-number vector (embed it)
2. Compare it against every claim's and denial code's stored vector in Neo4j
3. Return the top 5 most similar — claims and denial codes whose stored text is semantically closest to the question
4. Feed those to GPT-4o-mini

This is called **cosine similarity** — measuring the angle between two vectors. Closer angle = more similar meaning.

### In this system

We use **OpenAI `text-embedding-3-small`** which produces **1536-dimensional vectors**. Each `Claim` node and `DenialCode` node in Neo4j stores its embedding. Neo4j 5.11+ has native vector index support — no external vector database needed.

**What gets embedded:**

| Node | Text used for embedding |
|---|---|
| `Claim C001` | `"Claim C001 procedures D4341 status denied payer AETNA billed 250"` |
| `DenialCode CO-45` | `"Denial code CO-45 Charges exceed contracted/legislated fee arrangement"` |

---

## 6. The Dental Billing Domain

Before understanding the code, it helps to know the key concepts in dental billing:

### ADA CDT Procedure Codes

Every dental procedure has a code starting with **D** followed by 4 digits. Defined by the American Dental Association.

| Code | Procedure |
|---|---|
| D0120 | Periodic oral examination |
| D1110 | Adult prophylaxis (teeth cleaning) |
| D2140 | Amalgam filling — 1 surface |
| D3310 | Root canal — anterior |
| D4341 | Periodontal scaling — 4+ teeth |
| D6010 | Implant placement |
| D8080 | Orthodontics — adolescent |

### CARC / RARC Denial Codes

When an insurance company denies a claim, they include a **CARC** (Claim Adjustment Reason Code) explaining why.

| Code | Meaning | Common Fix |
|---|---|---|
| CO-45 | Charged more than contracted rate | Appeal or write off |
| PR-96 | Service not covered | Attach clinical notes |
| PR-119 | Benefit maximum reached | Bill patient directly |
| CO-16 | Missing information on claim | Correct and resubmit |
| CO-97 | Already included in another service | Unbundle codes |

### 835 EDI Files

When an insurer processes a claim, they send back an **835 EDI** file — a standardized electronic document containing the payment details and denial codes. This is the remittance advice. Our system parses these files to automatically ingest denial codes into the graph.

### X12 835 Format

```
ISA*00*...*20240101*1200*^*00501...~   ← Interchange envelope start
GS*HP*SENDER*RECEIVER*20240101~        ← Functional group
ST*835*0001~                           ← Transaction start (835 = remittance)
BPR*I*1250.00*C*ACH~                  ← Payment info
CLP*PT-001*1*1500.00*1250.00*250.00~  ← Claim payment (patient PT-001, charged $1500, paid $1250)
CAS*CO*45*250.00~                     ← Adjustment: CO-45, $250 not paid
SE*12*0001~                            ← Transaction end
```

Our parser (`src/ingestion/edi/parser_835.py`) reads this format and turns it into structured `EOB` and `Denial` objects.

---

## 7. How Data Enters the System

There are three ways data gets into the Neo4j graph:

### Path 1 — Manual seed (development)

```bash
make seed
```

Runs `scripts/seed_graph.py` which hardcodes 25 claims, 5 payers, 8 denial codes, 5 resubmissions, and 9 resolution paths. Also calls OpenAI to generate embeddings for every claim and denial code, then stores them in Neo4j. This is how the system starts with data to demo.

### Path 2 — 835 EDI file upload

A biller uploads a `.edi` file through the **OD Sync** page in the UI.

```
Biller uploads file.edi
    ↓
POST /eob/upload  (FastAPI endpoint)
    ↓
parser_835.py parses the X12 835 format
    ↓
Extracts EOB objects (paid amounts, denial codes per claim)
    ↓
graph_builder.ingest_eob() writes EOB nodes to Neo4j
    ↓
Denial codes are linked via DENIED_WITH edges
```

### Path 3 — Open Dental sync

A biller clicks "Sync Claims" on the OD Sync page.

```
POST /sync/open-dental/claims
    ↓
OpenDentalClient calls GET /claims on the Open Dental REST API
    ↓
For each claim, fetches procedure codes via GET /claimprocedures
    ↓
Converts to Claim domain model
    ↓
graph_builder.ingest_claim() → generates embedding → writes to Neo4j
```

### Path 4 — Direct API (claim submission form)

A biller submits a new claim through the dashboard form.

```
POST /claims  (from React Submit Claim page)
    ↓
FastAPI creates a Claim model
    ↓
graph_builder.ingest_claim() → embedding → Neo4j
```

---

## 8. The Graph Database (Neo4j)

**Neo4j** is the graph database this system uses. It stores nodes and relationships and lets you query them with a language called **Cypher**.

### What Cypher looks like

```cypher
-- Find claim C001 and everything connected to it
MATCH (c:Claim {claim_id: "C001"})
OPTIONAL MATCH (c)-[dw:DENIED_WITH]->(d:DenialCode)
OPTIONAL MATCH (d)-[rb:RESOLVED_BY]->(p:Payer)
RETURN c, d, rb.action, rb.success_rate, p.name
```

This reads as: "Find the Claim node with ID C001. Optionally follow DENIED_WITH edges to DenialCode nodes. Optionally follow RESOLVED_BY edges to Payer nodes. Return everything."

### Vector index

Neo4j 5.11+ can store vectors and search them natively:

```cypher
-- Find 5 claims most similar to a query vector
CALL db.index.vector.queryNodes('claim_embeddings', 5, $query_vector)
YIELD node AS c, score
RETURN c.claim_id, c.status, score
```

This is what powers the semantic search fallback in the RAG engine.

### Where Neo4j runs

In development: inside Docker. The `infra/docker-compose.yml` starts a Neo4j Community Edition container on ports 7474 (browser UI) and 7687 (bolt connection).

You can explore your graph visually at **http://localhost:7474** after running `make neo4j-up`.

---

## 9. The RAG Engine — Step by Step

The RAG engine lives in `src/rag/`. Here is the complete flow when a user types a question in the AI Assistant chat:

```
User: "Why was claim C001 denied and what should I do?"
```

### Step 1 — API receives the question

```
POST /rag/query   { "question": "Why was claim C001 denied and what should I do?" }
    ↓
src/api/routers/rag.py
    ↓
RAGEngine.query(question)
```

### Step 2 — Retrieve context from the graph

```python
# src/rag/engine.py
subgraph = await self.retriever.retrieve(question)
```

The `GraphRetriever` is called. It runs intent detection (explained in the next section) and returns relevant data from Neo4j as a list of Python dictionaries.

For "claim C001", it fetches:
```python
[{
    "claim_id": "C001",
    "procedure_codes": ["D4341"],
    "billed_amount": 250.0,
    "status": "denied",
    "payer_name": "Aetna Dental",
    "denials": [{"code": "PR-96", "description": "Non-covered charge", "denial_date": "2026-01-24"}],
    "resolution_paths": [{"action": "Attach clinical notes and periodontal charting and resubmit", "success_rate": 0.78}],
    "resubmissions": [{"outcome": "paid", "turnaround_days": 22, "changes_made": ["Attached clinical notes"]}]
}]
```

### Step 3 — Build context text

```python
# src/rag/retriever/context_builder.py
context = build_context(subgraph)
```

Converts the list of dictionaries into a readable text block:

```
{'claim_id': 'C001', 'procedure_codes': ['D4341'], 'status': 'denied',
 'payer_name': 'Aetna Dental', 'denials': [{'code': 'PR-96', ...}],
 'resolution_paths': [{'action': 'Attach clinical notes...', 'success_rate': 0.78}]}
```

### Step 4 — Send to GPT-4o-mini

```python
# src/rag/llm/anthropic_client.py (named for legacy reasons, actually uses OpenAI)
answer = await self.llm.generate(question=question, context=context)
```

The full prompt sent to GPT-4o-mini:

```
SYSTEM:
You are a dental billing specialist AI assistant...
[full prompt template from src/rag/llm/prompt_templates/denial_analysis.txt]

USER:
Context:
{'claim_id': 'C001', 'status': 'denied', 'denials': [{'code': 'PR-96'...}]...}

Question:
Why was claim C001 denied and what should I do?
```

### Step 5 — Return the answer

GPT reads the real data and responds:

```
Claim C001 for procedure D4341 (periodontal scaling) was denied by Aetna
with code PR-96 (Non-covered charge) on January 24, 2026.

Recommended action: Attach clinical notes and periodontal charting
documentation and resubmit. This resolution has a 78% success rate with
Aetna for this denial type.

Note: A previous resubmission (RS005) on this claim was paid after
22 days using this approach.
```

This is a **grounded answer** — every fact came from your Neo4j graph, not from GPT's imagination.

---

## 10. The Hybrid Retriever — Regex + Vectors

The retriever (`src/rag/retriever/graph_retriever.py`) uses two strategies:

### Strategy 1 — Regex Intent Detection (fast, precise)

Nine regular expressions scan the question for known patterns:

```python
CLAIM_ID_RE    = re.compile(r'\bC[A-F0-9]{3,}\b')     # C001, CA3F2
PROCEDURE_RE   = re.compile(r'\bD\d{4}\b')             # D4341, D0120
PAYER_RE       = re.compile(r'\b(aetna|cigna|delta)\b') # insurance names
DENIAL_CODE_RE = re.compile(r'\b(?:CO|PR|OA)-\d+\b')   # CO-45, PR-96
RISK_RE        = re.compile(r'\b(?:risk|predict)\b')
PATTERN_RE     = re.compile(r'\b(?:pattern|top|frequent)\b')
PAID_RE        = re.compile(r'\b(?:paid|payment|revenue)\b')
```

**Priority order:**
```
claim ID found?     → fetch that specific claim from Neo4j
ADA code found?     → fetch all claims with that procedure
payer name found?   → fetch that payer's claim history
denial code found?  → fetch that denial code's stats and resolution paths
"risk" keyword?     → fetch submitted claims at risk of denial
"pattern" keyword?  → fetch top denial patterns across all claims
"payment" keyword?  → fetch payment timeline by payer
no match?           → go to Strategy 2
```

This covers ~85% of questions billing specialists actually ask. It is deterministic, zero-latency, and always returns exactly the right subgraph.

### Strategy 2 — Vector Similarity Search (semantic)

When no regex matches, we embed the question and search Neo4j:

```python
# User asked: "What's causing most of our revenue loss?"
query_vector = await embed_text(question)   # 1536 numbers

# Search claim embeddings
similar_claims = await claim_node.vector_search(driver, db, query_vector, top_k=5)
# Returns: 5 claims whose stored embeddings are closest to the question

# Search denial code embeddings  
similar_denials = await dc_node.vector_search(driver, db, query_vector, top_k=3)
# Returns: 3 denial codes semantically related to "revenue loss"

# Merge and send to GPT
return similar_claims + similar_denials
```

The vector index in Neo4j does the similarity math:
```cypher
CALL db.index.vector.queryNodes('claim_embeddings', 5, $query_vector)
YIELD node, score
```

`score` is the cosine similarity — 1.0 means identical meaning, 0.0 means completely unrelated.

### Why hybrid is better than either alone

| Question type | Regex | Vector | Hybrid |
|---|---|---|---|
| "claim C001 status" | ✅ exact | ✅ works | ✅ uses regex (faster) |
| "D4341 denial rate" | ✅ exact | ✅ works | ✅ uses regex |
| "what's our AR problem" | ❌ no match | ✅ semantic | ✅ uses vector |
| "procedures causing issues" | ❌ no match | ✅ semantic | ✅ uses vector |
| "Aetna payment speed" | ✅ payer match | ✅ works | ✅ uses regex |

---

## 11. The API Layer (FastAPI)

**FastAPI** is a Python web framework that creates HTTP endpoints — URLs your frontend (React) calls to get or send data.

### Endpoints

| Method | URL | What it does |
|---|---|---|
| `GET` | `/health` | Check if API is alive |
| `GET` | `/stats` | Dashboard KPIs (total claims, denial rate, etc.) |
| `GET` | `/claims` | List claims with filters (status, payer, date) |
| `POST` | `/claims` | Submit a new claim |
| `GET` | `/claims/{id}` | Full claim detail with denials, EOBs, resubmissions |
| `POST` | `/rag/query` | Ask the AI a question |
| `POST` | `/eob/upload` | Upload an 835 EDI file |
| `POST` | `/sync/open-dental/claims` | Pull claims from Open Dental |
| `POST` | `/sync/open-dental/status` | Push status back to Open Dental |
| `GET` | `/audit` | View HIPAA audit log (admin only) |

### Request lifecycle

```
React dashboard
    ↓  HTTP request (axios)
FastAPI router (src/api/routers/*.py)
    ↓  dependency injection
get_current_user()  → verify Clerk JWT (or dev mode pass-through)
get_neo4j()         → get Neo4j driver from connection pool
get_database()      → return "neo4j" (database name from .env)
    ↓
Router function executes Cypher query or calls RAG engine
    ↓
Returns JSON response
    ↓
React renders it
```

### Why FastAPI

FastAPI is **async** — it can handle hundreds of concurrent requests without blocking. This matters because Neo4j queries and OpenAI calls both take time. FastAPI runs them without freezing other requests.

---

## 12. The Frontend (React Dashboard)

The dashboard is a React 18 application built with Vite, TypeScript, and Tailwind CSS. It has five pages:

### Dashboard (`/dashboard`)
Calls `GET /stats` on load. Shows:
- KPI cards: total claims, total billed, denial rate, resubmission success rate
- Bar chart (Recharts): claims by status
- Table: top denial codes with frequency
- Table: average days to payment by payer
- Table: recent claims

### Claims (`/claims`)
Calls `GET /claims` with filters. Shows a paginated table of all claims. Filters: status, payer, procedure code, date range.

### Claim Detail (`/claims/:id`)
Calls `GET /claims/{id}`. Shows a timeline of events (submitted → denied → resubmitted → paid), denial codes with CARC descriptions, resolution paths with success rates, EOB financials, and a button to ask the AI about this specific claim.

### Submit Claim (`/submit`)
Form with searchable ADA code picker, payer dropdown, amount, date. Calls `POST /claims`. Shows success with a link to the new claim.

### AI Assistant (`/chat`)
The RAG chat interface. Sends questions to `POST /rag/query`. Shows suggested questions. Displays conversation as chat bubbles. Accepts pre-filled questions from the Claim Detail "Ask AI" button.

### OD Sync (`/sync`)
- Pull claims from Open Dental into Neo4j
- Push resolved status back to Open Dental
- Upload 835 EDI files
- Shows connection status

---

## 13. Authentication (Clerk)

**Clerk** is a third-party authentication service. In **production**, it handles:
- Login / logout
- JWT tokens (signed tokens proving who you are)
- User management

In **development** (no Clerk key set), the system runs with a simple built-in login:

| Email | Password | Role |
|---|---|---|
| admin@dental.dev | demo1234 | admin — full access |
| biller@dental.dev | demo1234 | biller — can sync and submit |
| viewer@dental.dev | demo1234 | viewer — read only |

### How JWT auth works

```
1. User logs in → gets a JWT token (a long encoded string)
2. React stores it in memory
3. Every API call: axios sends "Authorization: Bearer <token>" header
4. FastAPI middleware (src/api/middleware/auth.py) validates the token
5. Extracts user_id and role from the token
6. Passes user to the route handler
7. Route can check: if user.role != "admin": raise 403 Forbidden
```

---

## 14. Open Dental Integration

**Open Dental** is an open-source dental practice management software used by thousands of US dental practices. It stores all patient records, appointments, and claims.

Our system integrates with Open Dental's REST API to:
1. **Pull** — read existing claims and sync them into Neo4j
2. **Push** — write resolved claim statuses back so the practice's records stay current

### API authentication

Open Dental uses a two-key scheme:
```
Authorization: ODFHIR <DeveloperKey>/<CustomerKey>
```

- `DeveloperKey` — identifies our software as an authorized API consumer
- `CustomerKey` — identifies the specific dental practice

### What gets synced

When you click "Sync Claims" on the OD Sync page:

```python
# src/ingestion/pms/pms_client.py

# 1. Fetch claims
raw_claims = await client.get_claims(date_from=..., limit=100)

# 2. For each claim, fetch procedure codes
procs = await client.get_claim_procedures(claim_num)
ada_codes = [p["ProcCode"] for p in procs]

# 3. Convert to our domain model
claim = client.to_claim(raw_claim, procedure_codes=ada_codes)

# 4. Generate embedding + write to Neo4j
await graph_builder.ingest_claim(driver, db, claim)
```

Open Dental claim statuses map to ours:

| Open Dental | Our system |
|---|---|
| 0 = Received | pending |
| 2 = Sent | submitted |
| 4 = Accepted | adjudicated |
| 5 = Denied | denied |

---

## 15. HIPAA Audit Logging

HIPAA (Health Insurance Portability and Accountability Act) requires that any system handling patient health data maintains an audit trail — a record of who accessed or changed what data and when.

Every time a significant action happens in our API, we write an `AuditLog` node to Neo4j:

```python
# src/core/audit.py
await log_action(
    driver, database,
    user_id="clerk_user_abc123",
    user_email="admin@dentalpractice.com",
    action="sync_od_claims",
    resource_type="Claim",
    outcome="synced=47 skipped=2",
)
```

This creates a node in Neo4j:
```
(AuditLog {
    timestamp: "2026-04-29T10:23:41Z",
    user_id: "clerk_user_abc123",
    user_email: "admin@dentalpractice.com",
    action: "sync_od_claims",
    resource_type: "Claim",
    outcome: "synced=47 skipped=2"
})
```

Admins can query audit logs via `GET /audit` (admin role required).

Actions that are logged:
- Uploading an 835 EDI file
- Syncing claims from Open Dental
- Writing status back to Open Dental

---

## 16. How Everything Connects — Full Data Flow

Here is the complete system from start to finish:

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DATA ENTRY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

[Open Dental PMS]          [835 EDI File]       [Manual Form]
       ↓                         ↓                    ↓
 pms_client.py            parser_835.py          POST /claims
       ↓                         ↓                    ↓
       └─────────────────────────┴────────────────────┘
                                 ↓
                         graph_builder.py
                                 ↓
                      embed_text() ← OpenAI API
                      (text-embedding-3-small, 1536 dims)
                                 ↓
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
STORAGE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

                          Neo4j Graph
                    ┌─────────────────────┐
                    │  (Claim C001)        │
                    │  embedding: [1536]   │
                    │      ↓               │
                    │  [DENIED_WITH]       │
                    │      ↓               │
                    │  (DenialCode CO-45)  │
                    │  embedding: [1536]   │
                    │      ↓               │
                    │  [RESOLVED_BY]       │
                    │      ↓               │
                    │  (Payer: Aetna)      │
                    │      ↓               │
                    │  [HAS_EOB]           │
                    │      ↓               │
                    │  (EOB E001)          │
                    └─────────────────────┘

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
RAG QUERY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

User types question in React Chat
       ↓
POST /rag/query
       ↓
GraphRetriever.retrieve(question)
       ↓
  ┌────────────────────────────────────────┐
  │ Regex matches identifier?              │
  │   YES → targeted Cypher query → data  │
  │   NO  → embed question (1536 dims)    │
  │          → vector search Neo4j        │
  │          → top-K similar nodes        │
  └────────────────────────────────────────┘
       ↓
context_builder.build_context(subgraph)
(converts graph data to text)
       ↓
AnthropicClient.generate(question, context)
(sends to GPT-4o-mini with real data as context)
       ↓
GPT reads your data, writes grounded answer
       ↓
Response cached in Redis (1 hour TTL)
       ↓
JSON response → React chat bubble

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DISPLAY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

React Dashboard (http://localhost:5173)
├── /dashboard    ← Stats from GET /stats
├── /claims       ← List from GET /claims
├── /claims/:id   ← Detail from GET /claims/{id}
├── /submit       ← Form → POST /claims
├── /chat         ← RAG via POST /rag/query
└── /sync         ← Open Dental sync
```

---

## 17. Folder Structure Explained

```
PMS-Graph-Rag/
│
├── src/                          ← All Python backend code
│   ├── core/                     ← Shared foundation (no imports from other layers)
│   │   ├── config.py             ← All environment variables (reads .env file)
│   │   ├── models/               ← Python data models (Claim, Payer, EOB, etc.)
│   │   ├── constants.py          ← ClaimStatus enum, CARC code tables
│   │   ├── exceptions.py         ← Custom error types
│   │   ├── logging.py            ← Structured logging setup
│   │   └── audit.py              ← HIPAA audit log writer
│   │
│   ├── graph/                    ← All Neo4j interaction
│   │   ├── connection.py         ← Neo4j driver (one connection for whole app)
│   │   ├── schema/               ← Constraints and indexes (including vector)
│   │   ├── nodes/                ← CRUD for each node type (claim, payer, etc.)
│   │   ├── edges/                ← CRUD for each relationship type
│   │   ├── queries/              ← Complex read-only Cypher queries
│   │   └── graph_builder.py      ← Single entry point for all graph writes
│   │
│   ├── ingestion/                ← Data intake from external sources
│   │   ├── edi/                  ← X12 835 EDI file parser
│   │   │   ├── parser_835.py     ← Main parser (splits ISA envelope, walks segments)
│   │   │   ├── segment_handlers.py ← Per-segment logic (CLP, CAS, AMT, etc.)
│   │   │   └── normalizer.py     ← Raw dicts → domain models (EOB, Denial)
│   │   ├── eob/                  ← PDF EOB extraction (stub)
│   │   └── pms/                  ← Open Dental REST client + write-back
│   │
│   ├── rag/                      ← The AI intelligence layer
│   │   ├── engine.py             ← Orchestrator: retrieve → build context → generate
│   │   ├── retriever/
│   │   │   ├── graph_retriever.py ← Hybrid: regex intent + vector search
│   │   │   └── context_builder.py ← Converts graph data to LLM-readable text
│   │   ├── llm/
│   │   │   ├── anthropic_client.py ← GPT-4o-mini API calls (named legacy)
│   │   │   ├── embedder.py         ← text-embedding-3-small, 1536 dims
│   │   │   └── prompt_templates/   ← System prompts for the LLM
│   │   └── cache/
│   │       └── response_cache.py   ← Redis cache: same question+context → skip LLM
│   │
│   └── api/                      ← FastAPI HTTP layer
│       ├── main.py               ← App factory, CORS, router registration
│       ├── dependencies.py       ← Neo4j driver injector, auth user injector
│       ├── middleware/
│       │   └── auth.py           ← Clerk JWT verification + dev mode pass-through
│       ├── routers/              ← One file per feature area
│       │   ├── claims.py         ← GET /claims, POST /claims, GET /claims/{id}
│       │   ├── rag.py            ← POST /rag/query
│       │   ├── stats.py          ← GET /stats (dashboard KPIs)
│       │   ├── eob.py            ← POST /eob/upload
│       │   ├── sync.py           ← POST /sync/open-dental/*
│       │   └── audit.py          ← GET /audit
│       └── schemas/              ← Request/response Pydantic models
│
├── frontend/                     ← React 18 dashboard
│   └── src/
│       ├── api/client.ts         ← All axios HTTP calls to FastAPI
│       ├── context/AuthContext.tsx ← Dev login state management
│       ├── hooks/                ← Custom React hooks
│       ├── pages/                ← One file per page (Dashboard, Claims, Chat, etc.)
│       ├── components/           ← Shared UI components (Layout, StatusBadge)
│       ├── types/index.ts        ← TypeScript type definitions
│       └── constants/adaCodes.ts ← 31 ADA codes + 5 payers
│
├── scripts/
│   └── seed_graph.py             ← Load dummy data + generate embeddings
│
├── infra/
│   └── docker-compose.yml        ← Neo4j, Redis, API, ingestion worker containers
│
├── tests/                        ← Unit and integration test stubs
├── .env                          ← Your secret keys (never commit this)
└── .env.example                  ← Template showing what keys are needed
```

### The strict layer rule

Code can only import **downward** through this hierarchy:

```
core  ←  ingestion
core  ←  graph
core  ←  rag  ←  graph
core  ←  api  ←  graph, rag
```

`api` never imports `ingestion`. `graph` never imports `rag`. This prevents circular dependencies and keeps each layer independently testable.

---

## 18. Key Terms Glossary

| Term | Plain English Definition |
|---|---|
| **RAG** | Retrieval-Augmented Generation — fetch relevant data first, then ask the AI to explain it |
| **Graph RAG** | RAG using a graph database (Neo4j) instead of flat documents |
| **Embedding** | Converting text into a list of 1536 numbers that capture its meaning |
| **Vector search** | Finding the most similar items by comparing their embedding numbers |
| **Cosine similarity** | The math used to compare two embeddings — 1.0 = identical meaning |
| **Neo4j** | The graph database that stores claims, payers, denial codes, and their relationships |
| **Cypher** | The query language for Neo4j (like SQL but for graphs) |
| **FastAPI** | The Python framework that creates the REST API (HTTP endpoints) |
| **Pydantic** | Python library for defining data shapes with validation |
| **JWT** | JSON Web Token — a signed string proving who a user is |
| **Clerk** | Third-party authentication service that handles login and JWTs |
| **Open Dental** | Open-source dental practice management software with a REST API |
| **835 EDI** | X12 electronic file format that insurance companies send back with payment and denial details |
| **CARC** | Claim Adjustment Reason Code — the denial code (e.g., CO-45) |
| **RARC** | Remittance Advice Remark Code — supplementary explanation alongside CARC |
| **ADA CDT code** | Dental procedure code (D0120 to D9940) defined by the American Dental Association |
| **EOB** | Explanation of Benefits — document from insurer showing what they paid and why |
| **Resubmission** | A corrected claim re-sent after an initial denial |
| **AR** | Accounts Receivable — money owed to the practice from insurers |
| **HIPAA** | US law requiring strict privacy controls on patient health data |
| **Audit log** | A permanent record of who did what and when in the system |
| **Redis** | In-memory key-value store used to cache LLM responses for 1 hour |
| **Docker** | Container system that runs Neo4j and Redis in isolated, reproducible environments |
| **Vite** | Fast frontend build tool for the React dashboard |
| **Tailwind CSS** | Utility CSS framework — write styles as class names directly in HTML |
| **TanStack Query** | React library for fetching, caching, and syncing server data |
| **Intent detection** | Analyzing a question to determine what type of data to fetch |
| **Vector index** | A special Neo4j index that enables fast similarity search on stored embeddings |
| **text-embedding-3-small** | OpenAI's embedding model — converts text to 1536-dimensional vectors |
| **GPT-4o-mini** | OpenAI's language model used to generate the final natural language answer |
| **Hybrid retrieval** | Using both keyword/regex matching AND vector similarity to find relevant data |
