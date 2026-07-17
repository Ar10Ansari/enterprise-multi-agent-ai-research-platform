# Development Plan — Enterprise Multi-Agent AI Research Platform

> **Methodology**: Iterative, milestone-based. Each phase produces working, tested, deployable software.  
> **Target**: 1 Senior Engineer + 1 Mid-level Engineer, full-time.

---

## Phase 0 — Project Bootstrap (Days 1–2)

**Goal**: Working skeleton that proves the tech stack integrates correctly.

### Tasks
- [ ] Initialize Python project with `pyproject.toml` (uv package manager)
- [ ] Configure ruff (linting + formatting), mypy (type checking), pre-commit hooks
- [ ] Set up `docker-compose.yml` with: PostgreSQL 16, Redis 7, backend, frontend
- [ ] Create `backend/.env.example` with all required environment variables
- [ ] Initialize FastAPI app with lifespan (DB pool, Redis pool, embedding model load)
- [ ] Install LangGraph, LangChain, LiteLLM, SQLAlchemy 2.0 async, structlog
- [ ] Configure structlog with JSON processor (prod) and console processor (dev)
- [ ] Create `/api/v1/health` and `/api/v1/ready` endpoints
- [ ] Initialize Alembic; create first empty migration
- [ ] Stub React/TypeScript frontend with Vite + TailwindCSS
- [ ] Set up GitHub Actions CI: `ruff check`, `mypy`, `pytest` on every PR

**Deliverable**: `docker compose up` starts all services. Health check returns 200. CI is green.

---

## Phase 1 — Domain Model + Database (Days 3–5)

**Goal**: Core domain entities and database schema in place, tested.

### Tasks
- [ ] Implement `ResearchTask` aggregate root with status state machine
- [ ] Implement `Report` aggregate root with citation integrity invariant
- [ ] Implement `AgentRun` entity
- [ ] Implement value objects: `TaskId`, `ResearchQuery`, `Citation`, `TokenUsage`
- [ ] Write domain unit tests (zero infrastructure dependency)
- [ ] Create SQLAlchemy ORM models (separate from domain entities)
- [ ] Write Alembic migrations: `research_tasks`, `agent_runs`, `reports`, `document_chunks`
- [ ] Implement `PgTaskRepository` and `PgReportRepository`
- [ ] Implement abstract repository interfaces in domain layer
- [ ] Write integration tests against test PostgreSQL instance

**Deliverable**: Domain model fully tested. DB migrations run cleanly. Repositories pass integration tests.

---

## Phase 2 — LangGraph Graph + State (Days 6–8)

**Goal**: Graph topology wired and runnable with stub agents.

### Tasks
- [ ] Define `ResearchState` TypedDict with all fields and reducers
- [ ] Implement `BaseAgent` abstract class with logging hooks
- [ ] Implement all 8 agent stubs (return canned responses, no real LLM)
- [ ] Build `research_graph.py` — StateGraph with all nodes and edges
- [ ] Implement routing functions with allowlist validation
- [ ] Add step count guard (`max_steps=25`)
- [ ] Configure `AsyncPostgresSaver` checkpointer
- [ ] Write graph unit tests: verify routing logic with mocked agent outputs
- [ ] Test full graph with stub agents end-to-end (SQLite checkpointer for speed)

**Deliverable**: Full graph runs from start to end with stub agents. All routing paths tested. Checkpointing works.

---

## Phase 3 — Real Agent Implementations (Days 9–16)

**Goal**: Each agent works with real LLM calls and real tools.

### Order of Implementation

**Week 2, Days 1–2: Planner Agent**
- [ ] `PlannerAgent`: query → structured `list[SubTask]` via Gemini
- [ ] Pydantic output parsing for `TaskGraph` schema
- [ ] Prompt template in `prompts/planner_prompt.py` (versioned)
- [ ] Unit test: mock LLM returns valid task graph

**Week 2, Days 3–4: Retriever + Web Search Agents**
- [ ] `VectorSearchTool`: pgvector cosine search with metadata filter
- [ ] `SentenceTransformers` embedding wrapper (loaded at startup)
- [ ] `RetrieverAgent`: calls `vector_search_tool`, writes chunks to state
- [ ] `WebSearchTool`: Tavily API integration with timeout + domain allowlist
- [ ] `WebSearchAgent`: calls `web_search_tool`, writes results to state
- [ ] Integration tests with real pgvector (seeded test data)

**Week 2, Days 5–6: Verification Agent**
- [ ] `FactCheckTool`: cross-source consistency check (multi-source agreement)
- [ ] `VerificationAgent`: reads chunks + web results, writes `verified_facts`
- [ ] Prompt template for structured verification output
- [ ] Unit tests with mocked tool responses

**Week 2, Days 7–8: Critic + Writer Agents**
- [ ] `CriticAgent`: evaluates draft quality, emits quality score + critique
- [ ] `WriterAgent`: synthesizes verified facts → structured draft report
- [ ] Critic-Writer loop test: verify graph routes back on low score
- [ ] Prompt templates for both (versioned, parameterized)

**Week 3, Days 1–2: Citation Agent**
- [ ] `CitationAgent`: formats citations from source URLs in state
- [ ] `DocumentFetchTool`: HTTP fetch + title extraction
- [ ] Final report schema with structured sections + citation list
- [ ] End-to-end integration test: real query, all 8 agents, real LLM

**Deliverable**: Full pipeline runs end-to-end with real LLM. Produces structured cited report.

---

## Phase 4 — FastAPI API Layer (Days 17–19)

**Goal**: REST API and WebSocket streaming operational.

### Tasks
- [ ] `SubmitResearchTask` use case: validates, persists, queues background execution
- [ ] `POST /api/v1/tasks` endpoint — returns 202 with task_id
- [ ] `GET /api/v1/tasks/{task_id}` — returns status + agent_runs list
- [ ] `GET /api/v1/tasks/{task_id}/report` — returns final report
- [ ] `TaskOrchestrator` service: runs graph in asyncio background task
- [ ] WebSocket `/ws/tasks/{task_id}/stream`: subscribes to Redis pub/sub channel
- [ ] Redis pub/sub: domain events published as JSON to `task_events:{task_id}`
- [ ] `X-Correlation-ID` middleware: injects correlation ID into all requests
- [ ] Structured logging middleware: logs every request/response
- [ ] OpenAPI docs: complete descriptions, example request/response bodies
- [ ] API integration tests: `TestClient` + `pytest-asyncio`

**Deliverable**: Full REST API operational. WebSocket streaming tested. OpenAPI docs complete.

---

## Phase 5 — React Dashboard (Days 20–23)

**Goal**: Functional web UI for task submission, monitoring, and report viewing.

### Tasks
- [ ] Task submission form: query input, depth selector, submit button
- [ ] Task list page: paginated list of submitted tasks with status badges
- [ ] Task detail page: live agent progress feed via WebSocket
- [ ] Report view page: structured report with citations, quality score badge
- [ ] React Query for server state management (polling + WebSocket)
- [ ] Error states: task failed, network error, timeout
- [ ] Responsive layout (TailwindCSS)
- [ ] TypeScript strict mode — no `any` types

**Deliverable**: Dashboard connects to API. Full workflow testable via UI.

---

## Phase 6 — Observability + Testing (Days 24–27)

**Goal**: Production-grade observability and test coverage ≥ 85%.

### Tasks
- [ ] OpenTelemetry instrumentation: spans per agent node, LLM call spans
- [ ] Prometheus metrics: task duration, agent duration, LLM tokens, active tasks
- [ ] Grafana dashboard: key metrics panels + alert rules
- [ ] Complete unit test suite for all agents (mocked LLM)
- [ ] Integration test suite for full graph
- [ ] API contract tests
- [ ] Coverage report: enforce ≥ 85% in CI
- [ ] Load test: 10 concurrent research tasks, measure P95 latency

**Deliverable**: Full observability stack. Test coverage ≥ 85%. Load test passes.

---

## Phase 7 — Production Hardening + CI/CD (Days 28–30)

**Goal**: Production-deployable with full CI/CD pipeline.

### Tasks
- [ ] Multi-stage Dockerfiles (build stage + slim runtime stage)
- [ ] `.dockerignore` for build context efficiency
- [ ] Non-root user in containers (from `docker-expert` skill checklist)
- [ ] Docker health checks on all containers
- [ ] GitHub Actions CI: lint → type-check → test → build → push (on main)
- [ ] GitHub Actions release workflow: semantic versioning, release notes
- [ ] `README.md`: setup instructions, architecture diagram link, API reference
- [ ] Security review: OWASP top-10 checklist; input validation audit
- [ ] `docker-compose.prod.yml` with resource limits and restart policies

**Deliverable**: `git push` to main → CI/CD builds, tests, and publishes Docker image. Production Compose deploys cleanly.

---

## Milestone Summary

| Milestone | Days | Deliverable |
|---|---|---|
| **M0: Bootstrap** | 1–2 | Services run, CI green |
| **M1: Domain** | 3–5 | Domain model tested, DB migrated |
| **M2: Graph** | 6–8 | Graph runs with stub agents |
| **M3: Agents** | 9–16 | Full pipeline with real LLM |
| **M4: API** | 17–19 | REST + WebSocket operational |
| **M5: Frontend** | 20–23 | Dashboard functional |
| **M6: Observability** | 24–27 | Monitoring + ≥85% coverage |
| **M7: Production** | 28–30 | CI/CD, hardening, documentation |

**Total**: ~30 working days (6 weeks, 2 engineers)

---

## Implementation Order Rationale

1. **Domain first** — no framework dependency allows pure unit tests
2. **Graph second** — validates the architecture before real LLM costs are incurred
3. **Agents third** — real LLM integration happens on a validated scaffold
4. **API fourth** — thin layer over working use cases
5. **Frontend fifth** — integrates against stable API contract
6. **Observability last** — instrumented when the system is functionally complete

---

## Definition of Done (per feature)

- [ ] Unit tests written (mock LLM, mock repositories)
- [ ] Integration tests written (real DB, real Redis)
- [ ] structlog events emitted at entry and exit
- [ ] Pydantic schemas validate all inputs/outputs
- [ ] No secrets in code (`os.getenv()` or Pydantic settings only)
- [ ] Function/class has docstring
- [ ] CI pipeline is green

---

## What NOT to Build in Phase 1

These are explicitly deferred to Phase 2+:

- ❌ Kubernetes deployment manifests
- ❌ Multi-tenant RBAC and API key auth
- ❌ Document ingestion pipeline (assume corpus pre-loaded)
- ❌ Fine-tuning loops or RLHF
- ❌ Celery task queue (graph runs in asyncio background task in Phase 1)
- ❌ Agent evaluation automated benchmarking
- ❌ Billing metering
