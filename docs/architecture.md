# Architecture — Enterprise Multi-Agent AI Research Platform

> **Informed by skills**: `multi-agent-architect`, `langgraph`, `fastapi-pro`, `software-architecture`, `ddd-strategic-design`, `ddd-tactical-patterns`, `agent-memory-systems`, `event-sourcing-architect`, `python-pro`

---

## 1. Layered Architecture

The system follows **Clean Architecture** with three explicit layers. Dependencies flow inward only.

```
┌───────────────────────────────────────────────────────┐
│                  INFRASTRUCTURE LAYER                 │
│  FastAPI routes │ SQLAlchemy repos │ Redis │ LiteLLM  │
│  SentenceTransformers │ HTTP clients │ Docker         │
├───────────────────────────────────────────────────────┤
│                  APPLICATION LAYER                    │
│  Use cases │ LangGraph graph │ Agent nodes │ Services │
│  Command/Query handlers │ DTOs │ Port interfaces      │
├───────────────────────────────────────────────────────┤
│                   DOMAIN LAYER                        │
│  Entities │ Value Objects │ Aggregates │ Domain Events│
│  Repository interfaces │ Domain Services              │
└───────────────────────────────────────────────────────┘
```

**Rule**: Domain layer has zero imports from infrastructure or application layers.

---

## 2. Folder Structure

```
multi_agent_platform/
│
├── backend/
│   ├── app/
│   │   ├── domain/                        # Pure domain — no framework deps
│   │   │   ├── entities/
│   │   │   │   ├── research_task.py       # ResearchTask aggregate root
│   │   │   │   ├── agent_run.py           # AgentRun entity
│   │   │   │   └── report.py              # Report entity
│   │   │   ├── value_objects/
│   │   │   │   ├── task_id.py             # Typed UUID wrapper
│   │   │   │   ├── query.py               # ResearchQuery value object
│   │   │   │   └── citation.py            # Citation value object
│   │   │   ├── events/
│   │   │   │   ├── task_created.py        # Domain event
│   │   │   │   ├── agent_completed.py     # Domain event
│   │   │   │   └── report_ready.py        # Domain event
│   │   │   └── repositories/
│   │   │       ├── task_repository.py     # Abstract interface
│   │   │       └── report_repository.py   # Abstract interface
│   │   │
│   │   ├── application/                   # Use cases and orchestration
│   │   │   ├── use_cases/
│   │   │   │   ├── submit_research_task.py
│   │   │   │   ├── get_task_status.py
│   │   │   │   └── retrieve_report.py
│   │   │   ├── services/
│   │   │   │   ├── task_orchestrator.py   # Drives the LangGraph execution
│   │   │   │   └── embedding_service.py   # Port interface for embeddings
│   │   │   └── dtos/
│   │   │       ├── task_dto.py
│   │   │       └── report_dto.py
│   │   │
│   │   ├── agents/                        # One file per agent role
│   │   │   ├── base_agent.py              # Abstract base with logging
│   │   │   ├── planner_agent.py
│   │   │   ├── research_agent.py
│   │   │   ├── retriever_agent.py
│   │   │   ├── web_search_agent.py
│   │   │   ├── verification_agent.py
│   │   │   ├── critic_agent.py
│   │   │   ├── writer_agent.py
│   │   │   └── citation_agent.py
│   │   │
│   │   ├── graphs/                        # LangGraph topology
│   │   │   ├── state.py                   # ResearchState TypedDict + reducers
│   │   │   ├── research_graph.py          # StateGraph construction
│   │   │   └── routing.py                 # Conditional edge routing functions
│   │   │
│   │   ├── tools/                         # Tool definitions (one per tool)
│   │   │   ├── web_search_tool.py
│   │   │   ├── vector_search_tool.py
│   │   │   ├── document_fetch_tool.py
│   │   │   └── fact_check_tool.py
│   │   │
│   │   ├── memory/                        # Memory backends
│   │   │   ├── redis_session_memory.py    # Short-term working memory
│   │   │   ├── vector_store.py            # pgvector long-term memory
│   │   │   └── checkpointer.py            # LangGraph PostgresSaver wrapper
│   │   │
│   │   ├── prompts/                       # Versioned prompt templates
│   │   │   ├── planner_prompt.py
│   │   │   ├── critic_prompt.py
│   │   │   ├── writer_prompt.py
│   │   │   └── verification_prompt.py
│   │   │
│   │   ├── infrastructure/                # Concrete implementations
│   │   │   ├── db/
│   │   │   │   ├── models.py              # SQLAlchemy ORM models
│   │   │   │   ├── session.py             # Async session factory
│   │   │   │   └── repositories/
│   │   │   │       ├── pg_task_repository.py
│   │   │   │       └── pg_report_repository.py
│   │   │   ├── llm/
│   │   │   │   └── litellm_client.py      # LiteLLM gateway wrapper
│   │   │   ├── cache/
│   │   │   │   └── redis_client.py
│   │   │   └── search/
│   │   │       └── tavily_client.py       # Web search HTTP client
│   │   │
│   │   ├── api/                           # FastAPI presentation layer
│   │   │   ├── v1/
│   │   │   │   ├── router.py              # APIRouter aggregator
│   │   │   │   ├── tasks.py               # POST /tasks, GET /tasks/{id}
│   │   │   │   ├── reports.py             # GET /reports/{task_id}
│   │   │   │   └── health.py              # GET /health, /ready
│   │   │   ├── ws/
│   │   │   │   └── stream.py              # WebSocket /ws/tasks/{id}/stream
│   │   │   ├── middleware/
│   │   │   │   ├── correlation_id.py      # Inject X-Correlation-ID
│   │   │   │   └── logging_middleware.py
│   │   │   └── dependencies.py            # FastAPI dependency injection
│   │   │
│   │   ├── config/
│   │   │   └── settings.py                # Pydantic BaseSettings
│   │   │
│   │   └── main.py                        # FastAPI app factory + lifespan
│   │
│   ├── migrations/                        # Alembic migration scripts
│   ├── tests/
│   │   ├── unit/
│   │   │   ├── test_planner_agent.py
│   │   │   ├── test_verification_agent.py
│   │   │   └── test_domain_entities.py
│   │   ├── integration/
│   │   │   ├── test_research_graph.py
│   │   │   └── test_api_endpoints.py
│   │   └── conftest.py
│   ├── Dockerfile
│   ├── pyproject.toml
│   └── .env.example
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── hooks/
│   │   └── api/
│   ├── Dockerfile
│   └── package.json
│
├── docker-compose.yml
├── docker-compose.override.yml    # Dev overrides (hot-reload volumes)
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── release.yml
└── docs/                          # ← This directory
```

---

## 3. Domain Model

### Bounded Contexts

Per the `ddd-strategic-design` skill, three bounded contexts are identified:

| Context | Core Domain? | Description |
|---|---|---|
| **Research Orchestration** | ✅ Core | TaskGraph, AgentRun lifecycle, Report synthesis |
| **Knowledge Retrieval** | Supporting | Vector search, document ingestion |
| **Identity & Access** | Generic | Auth, API keys (Phase 2) |

### Aggregates

**`ResearchTask`** — Aggregate Root
```
ResearchTask
├── id: TaskId                    (Value Object — typed UUID)
├── query: ResearchQuery          (Value Object — immutable, validated)
├── status: TaskStatus            (PENDING|RUNNING|COMPLETED|FAILED)
├── task_graph: list[SubTask]     (produced by Planner Agent)
├── created_at: datetime
├── completed_at: datetime | None
└── raises domain events:
    ├── TaskCreated
    ├── TaskStarted
    └── TaskCompleted | TaskFailed
```

**`Report`** — Aggregate Root
```
Report
├── id: ReportId
├── task_id: TaskId               (foreign key into ResearchTask context)
├── content: ReportContent        (Value Object — structured sections)
├── citations: list[Citation]     (Value Object — immutable source refs)
├── quality_score: float          (0.0–1.0, set by Critic Agent)
└── generated_at: datetime
```

**`AgentRun`** — Entity (within ResearchTask aggregate)
```
AgentRun
├── id: AgentRunId
├── task_id: TaskId
├── agent_name: str
├── input_snapshot: dict          (state slice at entry)
├── output_snapshot: dict         (state slice at exit)
├── duration_ms: int
├── token_usage: TokenUsage       (Value Object)
└── error: str | None
```

### Value Objects

| Value Object | Invariants |
|---|---|
| `TaskId` | Non-empty UUID4 |
| `ResearchQuery` | 10–4000 chars, stripped, sanitized |
| `Citation` | URL validated, title non-empty, retrieved_at present |
| `TokenUsage` | prompt_tokens ≥ 0, completion_tokens ≥ 0 |
| `ReportContent` | Has summary, has at least 1 section |

---

## 4. LangGraph State Schema

All agent nodes share a single typed state. Only return dict slices of changed fields.

```python
from typing import Annotated, TypedDict
from operator import add
from langgraph.graph.message import add_messages

def merge_dicts(left: dict, right: dict) -> dict:
    return {**left, **right}

class ResearchState(TypedDict):
    # Immutable input
    task_id: str
    query: str
    
    # Planner output
    subtasks: list[dict]                               # TaskGraph
    
    # Research artifacts (accumulated)
    retrieved_chunks: Annotated[list[dict], add]       # Reducer: append
    web_results:      Annotated[list[dict], add]       # Reducer: append
    verified_facts:   Annotated[list[dict], add]       # Reducer: append
    
    # Agent-to-agent context
    context: Annotated[dict, merge_dicts]              # Reducer: merge
    
    # Control flow
    current_agent: str
    step_count:    int                                 # Loop guard (max=25)
    error:         str | None
    
    # Final outputs
    draft_report:  dict | None
    final_report:  dict | None
    citations:     Annotated[list[dict], add]          # Reducer: append
```

---

## 5. Agent Architecture

### Base Agent Contract

Every agent implements this interface (from `multi-agent-architect` skill):

```python
from abc import ABC, abstractmethod
from app.graphs.state import ResearchState

class BaseAgent(ABC):
    agent_name: str
    
    @abstractmethod
    async def run(self, state: ResearchState) -> dict:
        """Returns partial state dict — only updated keys."""
        ...
    
    def _log_entry(self, state: ResearchState) -> None:
        # structlog bound with task_id + agent_name
        ...
    
    def _log_exit(self, state: ResearchState, result: dict) -> None:
        ...
```

### Agent Tool Bindings (Principle of Least Privilege)

| Agent | Tools Bound |
|---|---|
| Planner | *(none — reasoning only)* |
| Research | *(orchestrates via graph routing)* |
| Retriever | `vector_search_tool` |
| Web Search | `web_search_tool`, `document_fetch_tool` |
| Verification | `fact_check_tool`, `vector_search_tool` |
| Critic | *(none — reasoning only)* |
| Writer | *(none — synthesis only)* |
| Citation | `document_fetch_tool` |

### Step Count Loop Guard

```python
def route_after_research(state: ResearchState) -> str:
    if state["step_count"] > 25:
        return "error_handler"
    if state["error"]:
        return "error_handler"
    return state["current_agent"]
```

---

## 6. Tool Architecture

Each tool is a `@tool`-decorated async function with strict input/output schemas.

```
tools/
├── web_search_tool.py     → Tavily API (SERP + content fetch)
├── vector_search_tool.py  → pgvector cosine similarity search
├── document_fetch_tool.py → HTTP fetch + markdown extraction
└── fact_check_tool.py     → Cross-source consistency check
```

**Tool Output Contract** — all tools return a structured dict:
```python
{
    "status": "success" | "error",
    "data": ...,         # Tool-specific payload
    "source_url": str,   # For citation tracking
    "retrieved_at": str  # ISO 8601 timestamp
}
```

---

## 7. Memory Architecture

Three memory tiers following the CoALA cognitive architecture (`agent-memory-systems` skill):

| Tier | Type | Backend | TTL | Purpose |
|---|---|---|---|---|
| **Working Memory** | In-graph state | LangGraph StateGraph | Request lifetime | Active task context |
| **Session Memory** | Short-term | Redis (Hash) | 3600s | Agent conversation history per session |
| **Long-term Memory** | Semantic | PostgreSQL + pgvector | Persistent | Research corpus, past task summaries |

### Memory Retrieval Pattern

Always filter by metadata before vector similarity (from `agent-memory-systems` skill):

```python
# Bad: semantic search only
results = await vector_store.similarity_search(query, k=5)

# Good: filter then search
results = await vector_store.similarity_search(
    query=query,
    k=5,
    filter={"task_id": task_id, "type": "verified_fact"}
)
```

### LangGraph Checkpointing

```python
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

checkpointer = AsyncPostgresSaver.from_conn_string(settings.DATABASE_URL)
graph = research_graph.compile(checkpointer=checkpointer)

# Resume from checkpoint
config = {"configurable": {"thread_id": task_id}}
result = await graph.ainvoke(initial_state, config=config)
```

---

## 8. Database Design

### PostgreSQL Tables

```sql
-- Core task tracking
CREATE TABLE research_tasks (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    query         TEXT NOT NULL CHECK (length(query) BETWEEN 10 AND 4000),
    status        VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    task_graph    JSONB,
    error_message TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    started_at    TIMESTAMPTZ,
    completed_at  TIMESTAMPTZ
);

-- LangGraph checkpoints (managed by langgraph-checkpoint-postgres)
-- Tables: checkpoints, checkpoint_blobs, checkpoint_writes

-- Agent execution audit trail
CREATE TABLE agent_runs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id         UUID NOT NULL REFERENCES research_tasks(id),
    agent_name      VARCHAR(50) NOT NULL,
    input_snapshot  JSONB,
    output_snapshot JSONB,
    duration_ms     INT,
    prompt_tokens   INT DEFAULT 0,
    completion_tokens INT DEFAULT 0,
    error           TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Final reports
CREATE TABLE reports (
    id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id       UUID NOT NULL UNIQUE REFERENCES research_tasks(id),
    content       JSONB NOT NULL,
    citations     JSONB NOT NULL DEFAULT '[]',
    quality_score NUMERIC(4,3) CHECK (quality_score BETWEEN 0 AND 1),
    generated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Vector memory for research corpus
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE document_chunks (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id     UUID REFERENCES research_tasks(id),
    content     TEXT NOT NULL,
    embedding   VECTOR(768),           -- all-MiniLM-L6-v2 dimensions
    source_url  TEXT,
    chunk_type  VARCHAR(30),           -- 'web_result', 'verified_fact', etc.
    metadata    JSONB DEFAULT '{}',
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX ON document_chunks USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);
CREATE INDEX ON document_chunks (task_id, chunk_type);
```

### Redis Data Structures

```
# Session working memory (per task)
KEY:   session:{task_id}:messages        TYPE: List  TTL: 3600s
KEY:   session:{task_id}:agent_context   TYPE: Hash  TTL: 3600s

# Rate limiting
KEY:   ratelimit:{api_key}:{minute}      TYPE: String  TTL: 60s

# Task status pub/sub (WebSocket streaming)
CHANNEL: task_events:{task_id}
```

---

## 9. API Design

Base URL: `/api/v1`

### Endpoints

```
POST   /api/v1/tasks                  → Submit research task
GET    /api/v1/tasks/{task_id}        → Get task status + progress
GET    /api/v1/tasks/{task_id}/report → Get final report
GET    /api/v1/health                 → Liveness probe
GET    /api/v1/ready                  → Readiness probe (DB + Redis check)

WS     /ws/tasks/{task_id}/stream     → Real-time agent progress stream
```

### Request/Response Schemas

**POST /api/v1/tasks**
```json
// Request
{
  "query": "Analyze the competitive landscape of enterprise AI platforms in 2026",
  "options": {
    "max_sources": 20,
    "enable_web_search": true,
    "depth": "comprehensive"
  }
}

// Response 202 Accepted
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "PENDING",
  "estimated_duration_seconds": 90,
  "stream_url": "/ws/tasks/550e8400.../stream"
}
```

**GET /api/v1/tasks/{task_id}**
```json
{
  "task_id": "550e8400...",
  "status": "RUNNING",
  "current_agent": "verification_agent",
  "step_count": 8,
  "agent_runs": [
    { "agent": "planner", "duration_ms": 2100, "status": "completed" },
    { "agent": "retriever", "duration_ms": 850, "status": "completed" },
    { "agent": "verification", "duration_ms": null, "status": "running" }
  ],
  "created_at": "2026-07-16T11:00:00Z"
}
```

**WebSocket /ws/tasks/{task_id}/stream**
```json
// Server-sent messages
{ "event": "agent_started", "agent": "planner", "timestamp": "..." }
{ "event": "agent_completed", "agent": "planner", "duration_ms": 2100 }
{ "event": "progress", "message": "Retriever found 14 relevant chunks" }
{ "event": "report_ready", "task_id": "...", "report_url": "/api/v1/tasks/.../report" }
```

---

## 10. Observability Architecture

Following the `observability-engineer` skill — three pillars:

### Structured Logging (structlog)
Every log event is bound with: `task_id`, `agent_name`, `correlation_id`, `step_count`

```python
import structlog

log = structlog.get_logger()

async def run(self, state: ResearchState) -> dict:
    log = structlog.get_logger().bind(
        task_id=state["task_id"],
        agent=self.agent_name,
        step=state["step_count"]
    )
    log.info("agent.started")
    # ...
    log.info("agent.completed", duration_ms=elapsed)
```

### Distributed Tracing (OpenTelemetry)
- Each agent node = one span
- Span attributes: `agent.name`, `task.id`, `llm.model`, `llm.tokens`
- Exported to OTLP collector (stdout in dev, Jaeger/Tempo in prod)

### Metrics
- `research_task_duration_seconds` — histogram by status
- `agent_run_duration_seconds` — histogram by agent_name
- `llm_tokens_total` — counter by model, agent
- `active_tasks` — gauge

### Health Endpoints
```python
GET /api/v1/health  → {"status": "ok"}                        # Liveness
GET /api/v1/ready   → {"status": "ok", "db": "ok", "redis": "ok"}  # Readiness
```

---

## 11. Engineering Review & Code Hardening Logs (2026-07-17)

During the final production hardening pass, the following engineering refinements were made to enforce strict compilation and check alignment:
1. **Type-Safe Routing Declarations**: Annotated the mapping dictionary class attributes in `ResearchWorkflowRouter` as `ClassVar` to eliminate mutable default warnings (`RUF012`) and ensure compliance with strict static check policies.
2. **Explicit Exception Assertions**: Replaced the blind `Exception` assertions in unit test suites with precise exception boundaries (e.g., catching `json.JSONDecodeError` explicitly in LLM validation testing), satisfying the `B017` standard.
3. **Module-level Imports Organization**: Corrected the import hierarchy in the FastAPI task router to resolve `E402` module-level import order errors.
4. **Strict TypeScript & React Hooks Integration**:
   - Wrapped critical Workspace search selection callbacks (`handleSelectTask`, `handleNewTaskView`) in `useCallback` hook memoizations.
   - Refined the dependency chains in workspace stream components to guarantee correct side-effect cleanups.
   - Resolved TanStack Query v5 generic type overrides (wrapping contextual query calls in explicit zero-argument arrow functions to align with `QueryFunction` signatures).
   - Upgraded component files to utilize strict type-only imports (`import type { ReactNode }`) in compliance with `verbatimModuleSyntax` rules.
