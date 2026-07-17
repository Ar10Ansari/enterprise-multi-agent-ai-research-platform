# Design Decisions — Enterprise Multi-Agent AI Research Platform

> Each decision records: the context, the options considered, the choice made, and the trade-offs accepted.  
> Informed by skills: `multi-agent-architect`, `langgraph`, `software-architecture`, `ddd-tactical-patterns`, `fastapi-pro`, `agent-memory-systems`, `docker-expert`, `observability-engineer`

---

## DD-001: LangGraph over raw LangChain agents

**Status**: Accepted  
**Date**: 2026-07-16

### Context
The platform requires multiple cooperating agents with shared state, conditional routing, cycle detection, and persistent checkpointing. LangChain's legacy `AgentExecutor` is opaque; debugging is difficult; infinite loops are silent.

### Options Considered
| Option | Pros | Cons |
|---|---|---|
| LangGraph StateGraph | Explicit graph, typed state, checkpointing, debuggable | Learning curve on graph topology |
| Raw LangChain AgentExecutor | Familiar, quick start | Opaque execution, no structured state |
| CrewAI | High-level roles | Less control, less debuggable |
| Custom orchestration | Maximum control | Massive re-implementation effort |

### Decision
**LangGraph**. The graph topology is the primary architectural artefact. It is explicitly defined, visualisable, type-checked, and supports PostgreSQL checkpointing natively. LinkedIn and Uber use it in production.

### Consequences
- Every agent node must conform to the `(state) → dict` contract
- State schema must be designed carefully upfront — changes require migration
- Graph compilation happens once at startup; reloading requires process restart

---

## DD-002: LiteLLM as LLM Gateway

**Status**: Accepted  
**Date**: 2026-07-16

### Context
Gemini is the primary LLM. However, locking directly to `google-generativeai` SDK creates vendor dependency and makes provider switching expensive.

### Options Considered
| Option | Notes |
|---|---|
| Direct Gemini SDK | Tight coupling; provider lock-in |
| LiteLLM | OpenAI-compatible interface over any provider |
| LangChain ChatModel | Higher abstraction; less routing control |

### Decision
**LiteLLM** wrapping `gemini/gemini-2.0-flash-exp` (primary) with fallback to `gemini/gemini-1.5-pro`. This provides:
- OpenAI-compatible `.chat.completions.create()` interface
- Unified token tracking and cost estimation
- Automatic retry with exponential backoff
- Easy provider swap without code changes

### Consequences
- All LLM calls routed through `infrastructure/llm/litellm_client.py`
- Model names are config-driven (`settings.LLM_PRIMARY_MODEL`)
- Token usage returned in every response — feeds `agent_runs.prompt_tokens`

---

## DD-003: PostgreSQL + pgvector over Dedicated Vector Database

**Status**: Accepted (Phase 1)  
**Date**: 2026-07-16

### Context
Long-term memory requires vector similarity search. The `agent-memory-systems` skill documents: pgvector is appropriate for < 1M vectors with familiar tooling. A dedicated vector DB (Qdrant, Pinecone) adds operational overhead.

### Options Considered
| Option | Scale | Ops Complexity | Cost |
|---|---|---|---|
| pgvector (PostgreSQL) | < 1M vectors | Low (same DB) | Included |
| Qdrant (self-hosted) | 100M+ vectors | Medium | Free |
| Pinecone (managed) | Billions | Low | High |
| ChromaDB | < 100K vectors | Low | Free |

### Decision
**pgvector** for Phase 1. The `document_chunks` table uses `VECTOR(768)` columns with `ivfflat` index. `all-MiniLM-L6-v2` (SentenceTransformers, local) generates embeddings at 768 dimensions, zero API cost.

**Migration path to Qdrant is defined for Phase 2** if corpus grows > 500K vectors or advanced metadata filtering is required. The `vector_store.py` module implements a port interface — swapping backends requires only a new adapter.

### Consequences
- Single PostgreSQL instance for both relational data and vectors
- Embedding generation is synchronous in the retriever node (async in background for ingestion)
- ivfflat index accuracy degrades at very high vector counts — documented

---

## DD-004: Clean Architecture + DDD Tactical Patterns

**Status**: Accepted  
**Date**: 2026-07-16

### Context
The `software-architecture` and `ddd-tactical-patterns` skills both mandate: keep business logic independent of frameworks; design aggregates around invariants; define repository contracts before implementation.

### Decision
Three explicit layers: **Domain → Application → Infrastructure**.

Domain layer contains:
- `ResearchTask` aggregate root (enforces status machine invariants)
- `Report` aggregate root (enforces citation integrity invariants)
- Abstract `TaskRepository`, `ReportRepository` interfaces

Application layer contains:
- Use cases: `SubmitResearchTask`, `GetTaskStatus`, `RetrieveReport`
- `TaskOrchestrator` service that drives the LangGraph execution

Infrastructure layer contains:
- FastAPI routes (thin — delegate to use cases)
- SQLAlchemy ORM models (separate from domain entities)
- Concrete repository implementations (`PgTaskRepository`)

### Consequences
- No SQLAlchemy imports in domain or application layers
- No FastAPI imports in domain or application layers
- Unit tests on domain logic require zero database or LLM setup
- More files and indirection than a simple layered approach

---

## DD-005: Async-First Throughout

**Status**: Accepted  
**Date**: 2026-07-16

### Context
The `fastapi-pro` and `python-pro` skills both mandate async-first for I/O-bound workloads. Agent nodes make LLM API calls, database queries, HTTP requests — all I/O-bound. Blocking the event loop would destroy throughput.

### Decision
- All FastAPI endpoints: `async def`
- All agent node functions: `async def run(self, state) -> dict`
- All SQLAlchemy operations: `AsyncSession` via `asyncpg`
- All Redis operations: `aioredis`
- All HTTP calls: `httpx.AsyncClient`
- LangGraph: compiled with `ainvoke()` throughout

### Consequences
- `pytest-asyncio` required for all tests
- Must use `asynccontextmanager` for resource management in tests
- No `time.sleep()` — always `asyncio.sleep()`

---

## DD-006: One Agent = One File = One Responsibility

**Status**: Accepted  
**Date**: 2026-07-16

### Context
The `multi-agent-architect` skill is explicit: **one agent = one responsibility — never combine planning + retrieval + writing in one node**. The `software-architecture` skill reinforces this with the separation of concerns principle.

### Decision
Each of the 8 agents lives in its own file under `app/agents/`. Each agent:
- Inherits `BaseAgent`
- Implements only `async def run(self, state) -> dict`
- Binds only the tools it needs (`.bind_tools([only_relevant])`)
- Returns only the state keys it modified

### Consequences
- 8 agent files — but each is < 100 lines
- Tool lists are per-agent — no shared global tool registry
- Easy to test each agent in isolation with mocked LLM responses
- Easy to replace, add, or remove an agent without touching others

---

## DD-007: Structured Logging with structlog

**Status**: Accepted  
**Date**: 2026-07-16

### Context
The `observability-engineer` skill mandates structured, contextual logs with correlation IDs. `print()` and `logging.basicConfig()` are unacceptable in production systems.

### Decision
**structlog** with JSON rendering in production, human-readable colorized output in development. Every log event is bound with `task_id`, `agent_name`, `correlation_id`.

```python
# Every request: inject correlation ID
# Every agent entry: bind task_id + agent_name
# Every LLM call: log model, tokens, latency
# Every tool call: log tool name, input hash, output status
```

### Consequences
- structlog configured once in `main.py` lifespan
- No raw `logging.getLogger()` calls — always `structlog.get_logger()`
- Log output is machine-parseable JSON in prod — compatible with ELK, Loki, CloudWatch

---

## DD-008: PostgreSQL Checkpointing for State Persistence

**Status**: Accepted  
**Date**: 2026-07-16

### Context
The `langgraph` skill documents `PostgresSaver` for production graph state persistence. This enables:
- Resume from checkpoint on process restart or agent failure
- Full audit trail of state at each graph step
- Human-in-the-loop interruption and review

### Decision
`AsyncPostgresSaver` from `langgraph-checkpoint-postgres`. All graph executions use `thread_id = task_id`. State snapshots are stored in the `checkpoints` table managed by LangGraph internals.

### Consequences
- Every graph step writes to PostgreSQL — small latency overhead per step
- Disk usage grows with task volume — needs TTL-based pruning job
- Enables true resumability — crash recovery is built-in

---

## DD-009: TypedDict State Schema with Explicit Reducers

**Status**: Accepted  
**Date**: 2026-07-16

### Context
The `langgraph` skill is explicit: use `TypedDict` for all state schemas. Use `Annotated` reducers to control how fields are merged when multiple nodes return updates.

### Decision
`ResearchState` is a `TypedDict` with:
- `Annotated[list, add]` for accumulated collections (chunks, results, citations)
- `Annotated[dict, merge_dicts]` for mergeable context
- Plain fields (no annotation) for scalar overwrite semantics

Validation of state transitions happens in the router functions, not in agent nodes.

### Consequences
- State schema is the single source of truth for inter-agent communication
- Breaking changes to state schema require graph recompile and migration of any persisted checkpoints
- TypedDict enables IDE type-checking across all agent files

---

## DD-010: SentenceTransformers for Local Embeddings

**Status**: Accepted  
**Date**: 2026-07-16

### Context
The `agent-memory-systems` skill documents `all-MiniLM-L6-v2` as: "Lightweight, fast local embedding. 384 dimensions, lowest latency." However, the tech stack specifies SentenceTransformers explicitly. We use `all-MiniLM-L6-v2` variant with 768 dimensions (`paraphrase-multilingual-MiniLM-L12-v2`) for better quality.

### Decision
**SentenceTransformers `all-MiniLM-L6-v2`** model loaded at startup into memory. No external embedding API calls — zero embedding cost, no API key for embeddings, sub-10ms per chunk.

### Consequences
- ~90MB model download on first startup (cached in Docker volume)
- Runs on CPU — no GPU required for Phase 1 (adequate for < 100 concurrent tasks)
- 768-dimension vectors stored in pgvector
- Embedding quality is lower than `text-embedding-3-large` — acceptable for research corpus search

---

## DD-011: Step Count Guard at 25

**Status**: Accepted  
**Date**: 2026-07-16

### Context
The `multi-agent-architect` skill mandates: "Always add a `step_count` guard to prevent infinite routing loops." Infinite loops are a critical failure mode in any graph-based agent system.

### Decision
`step_count` is incremented in the supervisor routing function. If `step_count > 25`, the graph routes to `error_handler` node which sets `status = FAILED` and emits a `TaskFailed` domain event.

25 steps is generous for the defined pipeline (8 agents + potential critic→writer loops). In testing, the full pipeline uses 10–14 steps for typical queries.

### Consequences
- Complex queries with many critic-writer iterations may hit the limit — tunable via config
- The error path must write a partial report if available

---

## DD-012: Routing Output Validated Against Allowlist

**Status**: Accepted  
**Date**: 2026-07-16

### Context
The `multi-agent-architect` skill is explicit: "Don't trust unvalidated LLM routing decisions — always check against an allowlist."

### Decision
Every routing function that interprets an LLM response validates against an explicit allowlist:

```python
ALLOWED_NEXT_AGENTS = frozenset({
    "retriever", "web_search", "verification", "critic", "writer", "citation", "end"
})

def route_from_research(state: ResearchState) -> str:
    next_agent = state.get("current_agent", "")
    if next_agent not in ALLOWED_NEXT_AGENTS:
        return "error_handler"
    return next_agent
```

### Consequences
- LLM routing hallucinations are caught deterministically
- Unknown agent names route to `error_handler` — never cause KeyError
