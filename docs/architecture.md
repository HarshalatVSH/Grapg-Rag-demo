# Architecture

## Data Flow

```
835 EDI / EOB PDF
      │
      ▼
src/ingestion/          Parse → validate → produce domain models
      │
      ▼
src/graph/              Write nodes + edges to Neo4j
graph_builder.py        (Claim, Payer, DenialCode, EOB, Resubmission)
      │
      ├──────────────────────────────────────┐
      ▼                                      ▼
src/rag/                              src/api/
graph_retriever.py                    FastAPI routers
  → context_builder.py                  /claims, /denials,
  → anthropic_client.py                 /resubmissions, /eob,
  → RAG answer                          /rag/query
                                              │
                                              ▼
                                    PMS write-back
                                    src/ingestion/pms/write_back.py
```

## Layer Rules

- `core` has zero dependencies on other `src/` layers — it is imported by everyone.
- `ingestion` imports `core` only. It never imports `api` or `rag`.
- `graph` imports `core` only.
- `rag` imports `core` and `graph`.
- `api` imports `core`, `graph`, and `rag`. It never imports `ingestion` directly.

## Neo4j Graph Schema

See `docs/graph-schema.md` for node properties and edge definitions.

## Key Design Decisions

- **Neo4j over Neptune**: Cypher tooling and local dev parity. Neptune is the migration path for AWS-native deployment.
- **Direct Anthropic SDK over LangChain**: Full prompt control and streaming. `langchain_chain.py` stub is available if hybrid vector+graph retrieval is needed later.
- **Redis cache for LLM responses**: Identical graph context + question combinations are cached to avoid redundant API calls.
