# Enterprise Multi-Agent AI Research Platform
## System Overview

> **Version**: 1.0.0 — Architecture Baseline  
> **Date**: 2026-07-16  
> **Status**: Pre-implementation Architecture Review  
> **Classification**: Internal Engineering Reference

---

## 1. Executive Summary

The **Enterprise Multi-Agent AI Research Platform** is a production-grade, orchestrated AI system designed to coordinate specialized autonomous agents that collaboratively decompose, execute, verify, and synthesize complex research tasks.

This is **not** a chatbot or a RAG pipeline. It is an enterprise-class orchestration layer where each agent has a single, bounded responsibility. The system is designed to meet the engineering bar set by internal AI platforms at organizations such as OpenAI, Anthropic, Databricks, and Bloomberg.

The platform accepts an unstructured research query from a human operator and produces a verified, cited, structured research report — through a deterministic, observable, auditable multi-agent graph.

---

## 2. Problem Statement

Modern research tasks at the enterprise level require:

- **Decomposition** of ambiguous, open-ended questions into structured subtasks
- **Parallel execution** of retrieval from multiple knowledge sources
- **Fact verification** against authoritative data before inclusion in reports
- **Critique and revision** of generated content to prevent hallucination
- **Citation tracking** to maintain intellectual integrity and provenance
- **Observability** at every step for auditability, debugging, and cost tracking

No single LLM call can reliably perform all of these at enterprise quality. This platform solves that by decomposing the pipeline into **specialist agents** connected via a **typed state graph** (LangGraph).

---

## 3. Platform Scope

### In Scope
- Multi-agent orchestration via LangGraph StateGraph
- REST API (FastAPI) for research task submission and status polling
- WebSocket streaming for real-time agent progress updates
- PostgreSQL-backed task persistence with LangGraph checkpointing
- Redis-backed agent working memory and session cache
- pgvector / SentenceTransformers for semantic document retrieval
- Gemini (primary LLM) via LiteLLM abstraction layer
- Structured logging (structlog) and distributed tracing (OpenTelemetry)
- React/TypeScript dashboard for task monitoring and report viewing
- Docker Compose for local development; production-ready container manifests
- GitHub Actions CI/CD pipeline

### Out of Scope (Phase 1)
- Kubernetes cluster deployment (Phase 2)
- Multi-tenant RBAC (Phase 2)
- Fine-tuning or RLHF loops on agent outputs
- Real-time collaborative editing of research reports
- Billing and usage metering (Phase 3)

---

## 4. High-Level Agent Pipeline

```
User Request
     │
     ▼
┌─────────────────────┐
│   Planner Agent     │  Decomposes request → TaskGraph (structured subtasks)
└─────────┬───────────┘
          │ TaskGraph
          ▼
┌─────────────────────┐
│  Research Agent     │  Assigns subtasks to downstream agents; coordinates flow
└─────────┬───────────┘
          │
     ┌────┴────┐
     │         │ (parallel fan-out)
     ▼         ▼
┌─────────┐ ┌──────────────┐
│Retriever│ │Web Search    │
│Agent    │ │Agent         │
└────┬────┘ └──────┬───────┘
     │              │
     └──────┬───────┘
            │ (merge)
            ▼
┌─────────────────────┐
│ Verification Agent  │  Cross-checks facts across sources
└─────────┬───────────┘
          │
          ▼
┌─────────────────────┐
│   Critic Agent      │  Evaluates quality, completeness, logical gaps
└─────────┬───────────┘
          │
          ▼
┌─────────────────────┐
│   Writer Agent      │  Synthesizes findings into structured prose report
└─────────┬───────────┘
          │
          ▼
┌─────────────────────┐
│  Citation Agent     │  Formats citations; attaches source provenance
└─────────┬───────────┘
          │
          ▼
     Final Report
```

### Agent Responsibilities (Single Responsibility Principle)

| Agent | Role | Key Output |
|---|---|---|
| **Planner** | Decomposes query → TaskGraph | `list[ResearchTask]` |
| **Research** | Coordinates subtask execution | Dispatched sub-workflows |
| **Retriever** | Vector similarity search on internal corpus | `list[RetrievedChunk]` |
| **Web Search** | Live web search via tool call | `list[WebResult]` |
| **Verification** | Cross-source fact checking | `list[VerifiedFact]` |
| **Critic** | Quality/completeness evaluation | `CritiqueReport` |
| **Writer** | Synthesis into structured report | `DraftReport` |
| **Citation** | Source formatting and provenance | `FinalReport` with citations |

---

## 5. Technology Stack

### Backend

| Technology | Version | Purpose |
|---|---|---|
| Python | 3.12+ | Primary runtime |
| FastAPI | 0.115+ | Async REST API + WebSocket |
| LangGraph | 0.2+ | Agent graph orchestration |
| LangChain | 0.3+ | LLM abstractions, tool calling |
| LiteLLM | 1.x | Unified LLM gateway (Gemini primary) |
| Pydantic v2 | 2.x | Data validation and schema enforcement |
| SQLAlchemy | 2.0+ | Async ORM |
| Alembic | 1.x | Database migrations |
| SentenceTransformers | 3.x | Local embedding generation |
| structlog | 24.x | Structured contextual logging |
| OpenTelemetry | 1.x | Distributed tracing |

### Infrastructure

| Technology | Purpose |
|---|---|
| PostgreSQL 16 + pgvector | Primary DB + vector memory store |
| Redis 7 | Session cache, working memory, pub/sub |
| Docker + Docker Compose | Containerized local environment |
| GitHub Actions | CI/CD pipeline |

### Frontend

| Technology | Purpose |
|---|---|
| React 19 | Dashboard UI framework |
| TypeScript 5 | Type-safe frontend development |
| TailwindCSS 3 | Utility-first styling |
| React Query | Server state management |

---

## 6. Quality Attributes

| Attribute | Target | Mechanism |
|---|---|---|
| **Correctness** | Zero hallucinated facts in final reports | Verification Agent + Critic Agent |
| **Latency (P95)** | < 120 seconds end-to-end for standard queries | Parallel fan-out, streaming |
| **Availability** | 99.5% (Phase 1) | Health checks, Docker restart policies |
| **Observability** | Full trace per agent node per request | structlog + OpenTelemetry |
| **Testability** | ≥ 85% code coverage | pytest-asyncio, mock LLM responses |
| **Security** | No secrets in code; input sanitization | Pydantic validators, env-based config |
| **Extensibility** | New agents pluggable without core changes | Protocol-based agent interface |
| **Developer DX** | < 5 min local setup | Docker Compose, .env.example |

---

## 7. Non-Goals

- **This is not a general-purpose chatbot.** Every interaction is a structured research task with defined inputs and outputs.
- **This does not replace human researchers.** It accelerates and augments them.
- **This does not ingest live document streams.** Document ingestion is a separate pipeline concern.
- **Agent nodes do not call each other directly.** All communication passes through the shared LangGraph state object.

---

## 8. Key Engineering Decisions Summary

1. **LangGraph** chosen over raw LangChain agents for explicit, debuggable graph topology
2. **PostgreSQL with pgvector** chosen over dedicated vector DB (Pinecone/Qdrant) for Phase 1 to reduce operational complexity; Qdrant migration path documented
3. **LiteLLM** as LLM gateway for provider portability — Gemini primary, fallback paths defined
4. **Clean Architecture** with domain/application/infrastructure separation
5. **Typed state schema** (`TypedDict` with reducers) enforced for all graph nodes
6. **Async-first** throughout — all agent nodes, FastAPI endpoints, and DB operations are async
7. **Step count guard** at `max_steps=25` in the graph supervisor to prevent infinite loops
8. **Agents bind only the tools they need** — no shared global tool lists

Full rationale in `design_decisions.md`.
