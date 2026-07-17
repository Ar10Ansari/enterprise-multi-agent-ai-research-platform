# Changelog

All notable changes to this project will be documented in this file. The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/) and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-07-17

### Added
- Complete **Multi-Agent Research State Graph** using **LangGraph** orchestrating seven specialised agents: Planner, Retriever, Web Search, Verification, Critic, Writer, and Citation.
- **FastAPI Backend Services** exposing endpoints for async task submission, progress updates via Websocket connections, and diagnostics readiness/liveness checks.
- **PostgreSQL Persistence** backed by **SQLAlchemy** schemas and **Alembic** migrations.
- **pgvector Vector Store** integration for semantic long-term memory retrieval.
- **Redis Integration** managing workspace status pub/sub events and transient memory cache.
- **React 19 Frontend Dashboard** built on Vite, styled using **Tailwind CSS v4** featuring real-time stream graphs, dynamic workspace pages, and CLI-like terminal telemetry logs.
- **Comprehensive test suites** with unit testing mocks (`MockLLMProvider`) and database integration assertions.
- Root configuration matrices for **pre-commit hooks**, **Ruff**, **MyPy**, **EditorConfig**, **Docker Compose**, and **GitHub Actions CI/CD workflows**.
