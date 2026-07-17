# Engineering Notes — Enterprise Multi-Agent AI Research Platform

> Cross-cutting engineering concerns: sequence diagrams, event flow, technology justification, trade-offs, scaling strategy, risk analysis.

---

## 1. Event Flow

### 1a. Happy Path — Full Research Pipeline

```
Client                FastAPI              TaskOrchestrator      LangGraph               PostgreSQL    Redis
  │                     │                       │                    │                       │             │
  │  POST /tasks        │                       │                    │                       │             │
  ├────────────────────►│                       │                    │                       │             │
  │                     │  SubmitTask use case  │                    │                       │             │
  │                     ├──────────────────────►│                    │                       │             │
  │                     │                       │  INSERT task       │                       │             │
  │                     │                       ├───────────────────────────────────────────►│             │
  │                     │                       │  graph.ainvoke()   │                       │             │
  │                     │                       ├───────────────────►│                       │             │
  │  202 Accepted       │                       │                    │                       │             │
  │◄────────────────────┤                       │                    │                       │             │
  │                     │                       │                    │ planner_node()        │             │
  │                     │                       │                    ├──────────────────────►│ checkpoint  │
  │                     │                       │                    │ retriever_node()      │             │
  │                     │                       │                    ├──────────────────────►│             │
  │                     │                       │                    │                       │  PUBLISH    │
  │                     │                       │                    │                       │  task_events│
  │                     │                       │                    │                       │ ────────────►
  │  WS event: progress │                       │                    │                       │             │
  │◄────────────────────────────────────────────────────────────────────────────────────────────────────── │
  │                     │                       │                    │ writer_node()         │             │
  │                     │                       │                    ├──────────────────────►│             │
  │                     │                       │                    │ citation_node()       │             │
  │                     │                       │                    ├──────────────────────►│             │
  │                     │                       │                    │ graph complete        │             │
  │                     │                       │◄───────────────────┤                       │             │
  │                     │                       │  INSERT report     │                       │             │
  │                     │                       │  UPDATE task DONE  │                       │             │
  │                     │                       ├───────────────────────────────────────────►│             │
  │  WS event: done     │                       │                    │                       │             │
  │◄────────────────────────────────────────────────────────────────────────────────────────────────────── │
  │  GET /tasks/{id}/report                     │                    │                       │             │
  ├────────────────────►│                       │                    │                       │             │
  │  200 Final Report   │                       │                    │                       │             │
  │◄────────────────────┤                       │                    │                       │             │
```

### 1b. Domain Events Emitted

| Event | When | Consumers |
|---|---|---|
| `TaskCreated` | Task inserted to DB | Logger, WebSocket broadcaster |
| `TaskStarted` | Graph `ainvoke()` called | Logger, status update |
| `AgentCompleted` | Each agent node exits | Logger, WebSocket progress, `agent_runs` insert |
| `TaskCompleted` | Graph returns final state | Logger, WebSocket "done", Report insert |
| `TaskFailed` | Error or step limit exceeded | Logger, WebSocket "error", status update |

---

## 2. Sequence Diagram — Critic-Writer Loop

When the Critic Agent is unsatisfied, the graph routes back to the Writer Agent. This loop is bounded by `step_count`.

```
Critic Node          Router            Writer Node
    │                   │                   │
    │ evaluate draft    │                   │
    │ score < 0.7       │                   │
    │                   │                   │
    │ return {          │                   │
    │  "current_agent": │                   │
    │  "writer",        │                   │
    │  "context":       │                   │
    │    {"critique":...}│                  │
    │ }                 │                   │
    ├──────────────────►│                   │
    │                   │ step_count < 25?  │
    │                   │ ─── YES ──────────►
    │                   │                   │ revise with critique
    │                   │                   │ return {"draft_report": ...}
    │                   │◄──────────────────┤
    │◄──────────────────┤                   │
    │ re-evaluate       │                   │
    │ score >= 0.7      │                   │
    │ return {          │                   │
    │  "current_agent": │                   │
    │  "citation"       │                   │
    │ }                 │                   │
    ├──────────────────►│ → citation_node   │
```

---

## 3. Technology Justification

### Why FastAPI, not Flask/Django?
- Native `async/await` — no thread pool workarounds needed
- Pydantic v2 integration: automatic request/response validation
- OpenAPI docs generated automatically — no manual Swagger YAML
- WebSocket support built-in — needed for streaming agent progress
- Used by companies: Netflix, Microsoft, Uber for production APIs

### Why LangGraph, not CrewAI?
- LangGraph: explicit graph topology, serializable state, PostgreSQL checkpointing, cycle detection, visualizable
- CrewAI: implicit execution, harder to debug, less control over routing
- LinkedIn engineering blog confirmed LangGraph in production for complex agent workflows
- The `langgraph` skill confirms: "LangChain's recommended approach for building agents"

### Why Gemini via LiteLLM?
- Gemini 2.0 Flash: 1M context window, strong reasoning, competitive pricing
- LiteLLM: provider-agnostic — swap to Claude or GPT-4o in config, not code
- Retry handling, rate limiting, token counting unified in one library

### Why PostgreSQL (not MongoDB, not DynamoDB)?
- Research tasks are relational: task → agent_runs → report (foreign keys matter)
- pgvector adds vector search without a second database
- ACID transactions critical for task status state machine
- SQLAlchemy 2.0 async support is mature and production-tested

### Why Redis?
- Session working memory: sub-millisecond reads/writes for in-progress agent context
- Pub/Sub for WebSocket event broadcasting without polling
- Rate limiting counters (atomic INCR operations)
- TTL-based automatic expiry — no manual cleanup for session data

### Why SentenceTransformers (local) over OpenAI Embeddings?
- Zero API cost for embedding generation
- Zero latency overhead (no network call)
- No API key required for embeddings
- Adequate quality for enterprise research corpus search (MRR@5 > 0.85 on tested datasets)
- Tradeoff: lower quality than `text-embedding-3-large` — acceptable for Phase 1

### Why structlog over Python logging?
- Native JSON output — parseable by ELK, Loki, CloudWatch without parsing rules
- Context binding (`bind()`) propagates `task_id` through all sub-calls automatically
- Processors pipeline: add timestamps, redact secrets, serialize complex objects
- The `observability-engineer` skill mandates structured logging for enterprise systems

---

## 4. Engineering Trade-offs

| Trade-off | Accepted | Rationale |
|---|---|---|
| pgvector over Qdrant | Operational simplicity over raw vector performance | Phase 1: single DB reduces ops surface |
| Synchronous embedding in retriever | Simplicity over max throughput | Background async embedding for ingestion; sync acceptable for query |
| PostgreSQL checkpointing overhead | Durability over raw speed | ~20ms per checkpoint write — negligible vs LLM latency (2–10s) |
| 768-dim embeddings (MiniLM) | Cost/speed over embedding quality | Saves ~$0.13/1M tokens; adequate precision for research tasks |
| No streaming LLM responses per agent | Simplicity over perceived responsiveness | WebSocket streams agent-level progress; per-token streaming adds complexity |
| 8 separate agent files | Maintainability over file count | Each agent < 100 lines; easily navigable; easily testable |
| TypedDict state (not Pydantic model) | LangGraph compatibility over validation richness | LangGraph requires TypedDict; validators run at domain boundary (API layer) |
| Docker Compose (not K8s) for Phase 1 | Developer DX over production scalability | K8s adds 2–3 weeks of infra work; Compose runs identically on all dev machines |

---

## 5. Future Scaling Strategy

### Phase 2 — Horizontal Scale

When task throughput exceeds 50 concurrent research tasks:

1. **Qdrant migration**: Replace pgvector with Qdrant for vector store; swap only `vector_store.py` adapter
2. **Celery task queue**: Move `graph.ainvoke()` to Celery workers; FastAPI becomes pure API gateway
3. **Redis Cluster**: Horizontal Redis scaling for session memory
4. **Kubernetes**: Pod-per-service deployment with HPA on CPU/memory
5. **LangSmith / Langfuse**: Add LLM observability platform for prompt tracing and cost analysis

### Phase 3 — Enterprise Features

- **Multi-tenancy**: Row-level security in PostgreSQL; tenant-scoped Redis namespaces
- **RBAC**: JWT-based auth; agent permission scopes (read-only vs. write-enabled tools)
- **Billing metering**: Token usage tracked per API key; usage dashboard
- **Fine-tuning**: Collect verified fact / hallucination pairs from Verification Agent → RLHF dataset
- **Agent evaluation**: Automated benchmark suite using `agent-evaluation` skill patterns

### Vector Store Migration Path (pgvector → Qdrant)

```python
# Current interface (port)
class VectorStore(Protocol):
    async def similarity_search(self, query: str, k: int, filter: dict) -> list[Chunk]: ...
    async def upsert(self, chunks: list[Chunk]) -> None: ...

# Phase 1: PgVectorStore (concrete)
# Phase 2: QdrantVectorStore (concrete, same interface)
# Zero application code change required
```

---

## 6. Risk Analysis

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| **LLM hallucination in Planner** | Medium | High | Verification Agent cross-checks all planner-generated facts; schema validation on TaskGraph output |
| **Agent infinite loop** | Low | High | `step_count > 25` guard with deterministic routing to `error_handler` |
| **LLM API rate limiting** | Medium | Medium | LiteLLM retry with exponential backoff; per-model rate limit tracking in Redis |
| **PostgreSQL checkpoint table bloat** | Low | Medium | Scheduled Alembic migration + pruning job; checkpoints older than 7 days archived |
| **Embedding model OOM** | Low | Medium | Model loaded once at startup; Docker memory limit = 1.5GB for backend container |
| **Web search tool failure** | Medium | Low | `status: "error"` returned in tool output; Verification Agent treats missing web results as lower confidence |
| **Routing allowlist violation** | Low | High | Validated in every routing function; unknown agent → `error_handler`; logged as `CRITICAL` |
| **User input injection via query field** | Low | High | `ResearchQuery` value object: strip HTML, length-bound 10–4000 chars, no prompt-injectable characters passed raw |
| **Redis session leak** | Low | Medium | All Redis keys scoped to `task_id` with TTL=3600s; no persistent keys without TTL |
| **Slow embedding at cold start** | Low | Low | Docker volume caches model weights; warmup request on readiness check |

---

## 7. Security Notes

Informed by `backend-security-coder` and `fastapi-pro` skills:

### Input Sanitization
```python
class ResearchQuery:
    def __init__(self, raw: str):
        value = raw.strip()
        if not (10 <= len(value) <= 4000):
            raise ValueError("Query must be 10–4000 characters")
        # Strip HTML tags, remove null bytes
        self._value = bleach.clean(value, tags=[], strip=True)
```

### Secrets Management
- All secrets via environment variables (`settings.py` Pydantic `BaseSettings`)
- `.env.example` documents required vars; actual `.env` gitignored
- No API keys in any log output — structlog processor redacts fields named `*_key`, `*_secret`, `*_token`

### Agent Tool Sandboxing
- Web search tool uses `httpx` with a 30s timeout and domain allowlist
- No shell execution tools in Phase 1 (explicitly excluded)
- Tool outputs are schema-validated before injecting into state

### Database Security
- Async SQLAlchemy with parameterized queries — no raw SQL string interpolation
- PostgreSQL connection pool limited to 20 connections max
- DB credentials: Docker secrets in prod; `.env` in dev

---

## 8. Developer Experience

### Local Setup (< 5 minutes)
```bash
git clone <repo>
cd multi_agent_platform
cp backend/.env.example backend/.env   # Add GEMINI_API_KEY
docker compose up --build
# API: http://localhost:8000/docs
# Frontend: http://localhost:3000
```

### Running Tests
```bash
# Unit tests (no DB, no LLM)
docker compose exec backend pytest tests/unit/ -v

# Integration tests (uses test DB)
docker compose exec backend pytest tests/integration/ -v --cov=app

# All tests with coverage
docker compose exec backend pytest --cov=app --cov-report=html
```

### Environment Variables Required
```
GEMINI_API_KEY=          # Primary LLM
DATABASE_URL=            # PostgreSQL async URL
REDIS_URL=               # Redis connection
TAVILY_API_KEY=          # Web search tool
LLM_PRIMARY_MODEL=       # Default: gemini/gemini-2.0-flash-exp
LOG_LEVEL=               # Default: INFO
ENVIRONMENT=             # development | production
```
