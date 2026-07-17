# Enterprise Multi-Agent AI Research Platform

[![CI Pipeline](https://github.com/enterprise/multi-agent-research-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/enterprise/multi-agent-research-platform/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python Version](https://img.shields.io/badge/Python-3.12%20%7C%203.13%20%7C%203.14-green.svg)](https://python.org)
[![React Version](https://img.shields.io/badge/React-19.0-blue.svg)](https://react.dev)
[![Tailwind Version](https://img.shields.io/badge/TailwindCSS-v4.0-cyan.svg)](https://tailwindcss.com)

A production-grade, orchestrated AI research framework coordinating specialized autonomous agents to decompose, execute, verify, and synthesize complex research requests. 

This repository implements **Clean Architecture** patterns, leveraging **LangGraph** for deterministic multi-agent state orchestration, **pgvector** for vectorized semantic long-term memory, **Redis** for pub/sub-backed event streaming and working memory, and a custom **React/TypeScript** frontend styled using **Tailwind CSS v4**.

---

## 🗺️ Documentation Directory

We maintain complete, separate guides for every engineering concern:

| Guide | Description | Location |
| :--- | :--- | :--- |
| **System Overview** | Architecture principles, technology stack, and platform scope | [`docs/system_overview.md`](file:///d:/Projects/project3/Multi-Agent%20AI%20Research%20Platform/docs/system_overview.md) |
| **System Architecture** | Bounded contexts, data structures, and LangGraph topologies | [`docs/architecture.md`](file:///d:/Projects/project3/Multi-Agent%20AI%20Research%20Platform/docs/architecture.md) |
| **API Documentation** | REST HTTP endpoints, JSON schemas, and WebSocket event streams | [`docs/api_documentation.md`](file:///d:/Projects/project3/Multi-Agent%20AI%20Research%20Platform/docs/api_documentation.md) |
| **Developer Guide** | Local virtual environment setup, frontend development, and commands | [`docs/developer_guide.md`](file:///d:/Projects/project3/Multi-Agent%20AI%20Research%20Platform/docs/developer_guide.md) |
| **Testing Guide** | Pytest suites, mock providers, and coverage metrics | [`docs/testing_guide.md`](file:///d:/Projects/project3/Multi-Agent%20AI%20Research%20Platform/docs/testing_guide.md) |
| **Deployment Guide** | Docker Compose configurations, environmental variables, and staging | [`docs/deployment_guide.md`](file:///d:/Projects/project3/Multi-Agent%20AI%20Research%20Platform/docs/deployment_guide.md) |
| **Contributing Guide** | Code style guides, PR conventions, and commit formatting rules | [`docs/contributing_guide.md`](file:///d:/Projects/project3/Multi-Agent%20AI%20Research%20Platform/docs/contributing_guide.md) |

---

## ⚡ Quick Start

### Prerequisites
- **Python** (>= 3.12)
- **Node.js** (>= 20)
- **Docker & Docker Compose** (optional, recommended for production/DB services)

### 1. Ingest Environments
Clone the repository and copy the environment configurations:
```bash
cp backend/.env.example backend/.env
```

### 2. Start Infrastructure
Launch PostgreSQL, pgvector, and Redis using Docker Compose:
```bash
docker-compose up -d postgres redis
```

### 3. Launch Backend Server
Initialize the python virtual environment, apply migrations, and spin up FastAPI:
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 4. Launch Frontend Interface
Install packages and start the Vite development server using Tailwind v4:
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` to access the Enterprise Research Workspace.

---

## 🏛️ Architecture Matrix

```
                          ┌──────────────────────────────────────┐
                          │         React Frontend Workspace     │
                          └──────────────────┬───────────────────┘
                                             │ HTTP / WS
                                             ▼
                          ┌──────────────────────────────────────┐
                          │            FastAPI API Layer         │
                          └──────────────────┬───────────────────┘
                                             │ Dispatch
                                             ▼
                          ┌──────────────────────────────────────┐
                          │        LangGraph Orchestration       │
                          └──────────┬────────────────┬──────────┘
                                     │                │
            ┌────────────────────────┴─┐            ┌─┴────────────────────────┐
            │   Retrieval / Memory     │            │      Agent Solvers       │
            └──────────┬───────────────┘            └─────────┬────────────────┘
                       │                                      │
        ┌──────────────┼──────────────┐        ┌──────────────┼──────────────┐
        ▼              ▼              ▼        ▼              ▼              ▼
   PostgreSQL      pgvector         Redis   Planner        Retriever      Critic
  (Task Store)  (Semantic LTM)   (Pub/Sub)  Writer       Verification    Citation
```

For a detailed review of design decisions, memory tiers, and domain-driven aggregates, read the [System Architecture Guide](file:///d:/Projects/project3/Multi-Agent%20AI%20Research%20Platform/docs/architecture.md).

---

## 🛡️ License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
