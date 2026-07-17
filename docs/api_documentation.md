# API Documentation — Enterprise Multi-Agent AI Research Platform

This document details the REST API endpoints and WebSocket streaming contracts provided by the FastAPI backend application.

## 🚀 Base URL
- **Local Development**: `http://localhost:8000/api/v1`
- **WebSockets Endpoint**: `ws://localhost:8000/api/v1`

---

## 🧭 REST Endpoints Reference

### 1. Submit Research Task
Initiates a new multi-agent research workflow. The task is queued and executes in the background.

- **URL**: `/tasks`
- **Method**: `POST`
- **Status Code**: `202 Accepted`
- **Request Body (JSON)**:
```json
{
  "query": "Compare the performance of key-value databases in high-throughput applications in 2026.",
  "options": {
    "max_sources": 10,
    "enable_web_search": true,
    "depth": "comprehensive"
  }
}
```
- **Response Body (JSON)**:
```json
{
  "task_id": "9a0a7f14-a957-4187-8df9-14a511ef590e",
  "status": "PENDING",
  "estimated_duration_seconds": 90,
  "stream_url": "/ws/tasks/9a0a7f14-a957-4187-8df9-14a511ef590e/stream"
}
```

### 2. List Tasks
Retrieve a summary list of past and active research computations.

- **URL**: `/tasks`
- **Method**: `GET`
- **Query Parameters**:
  - `status` (string, optional): Filter by `PENDING`, `RUNNING`, `COMPLETED`, `FAILED`, `CANCELLED`
  - `limit` (integer, optional, default=50): Max items to return
  - `offset` (integer, optional, default=0): Pagination offset
- **Response Body (JSON)**:
```json
[
  {
    "task_id": "9a0a7f14-a957-4187-8df9-14a511ef590e",
    "status": "COMPLETED",
    "query_preview": "Compare the performance of key-value databases...",
    "step_count": 7,
    "created_at": "2026-07-17T12:00:00Z",
    "completed_at": "2026-07-17T12:01:15Z"
  }
]
```

### 3. Get Task Status
Inspect detailed execution history, in-flight status, and agent steps.

- **URL**: `/tasks/{task_id}`
- **Method**: `GET`
- **Response Body (JSON)**:
```json
{
  "task_id": "9a0a7f14-a957-4187-8df9-14a511ef590e",
  "status": "RUNNING",
  "step_count": 4,
  "query_preview": "Compare the performance of key-value databases...",
  "current_agent": "verification_agent",
  "error_message": null,
  "created_at": "2026-07-17T12:00:00Z",
  "started_at": "2026-07-17T12:00:02Z",
  "completed_at": null,
  "agent_runs": [
    {
      "id": "e84112e4-9844-482a-adff-8bc9efb12a01",
      "agent_name": "planner_agent",
      "status": "COMPLETED",
      "duration_ms": 2340,
      "prompt_tokens": 1200,
      "completion_tokens": 850,
      "error": null,
      "started_at": "2026-07-17T12:00:02Z",
      "completed_at": "2026-07-17T12:00:04Z"
    }
  ]
}
```

### 4. Get Compiled Report
Retrieve the final synthesized markdown, structured JSON contents, HTML markup, and verified citation sources.

- **URL**: `/reports/{task_id}`
- **Method**: `GET`
- **Response Body (JSON)**:
```json
{
  "report_id": "0df83a25-9ba1-482a-9e12-c2e5cfdf099b",
  "task_id": "9a0a7f14-a957-4187-8df9-14a511ef590e",
  "content": {
    "summary": "Key-value database architectures evaluated...",
    "sections": [
      {
        "heading": "Introduction & Scope",
        "content": "Detailed assessment content..."
      }
    ],
    "markdown": "# Key-Value Databases in 2026...",
    "html": "<h1>Key-Value Databases in 2026</h1>..."
  },
  "citations": [
    {
      "url": "https://example.com/db-benchmark",
      "title": "2026 Key-Value Storage Performance Matrix",
      "retrieved_at": "2026-07-17T12:00:45Z",
      "snippet": "Benchmark data showing Redis vs RocksDB...",
      "domain": "example.com"
    }
  ],
  "quality_score": 0.94,
  "generated_at": "2026-07-17T12:01:14Z"
}
```

### 5. Diagnostics Liveness Probe
Indicates whether the FastAPI HTTP server is up and responsive.

- **URL**: `/health`
- **Method**: `GET`
- **Response Body (JSON)**:
```json
{
  "status": "ok",
  "service": "multi-agent-research-platform",
  "version": "0.1.0",
  "environment": "development"
}
```

### 6. Diagnostics Readiness Probe
Validates the availability of internal and external dependencies (PostgreSQL, Redis connection health).

- **URL**: `/ready`
- **Method**: `GET`
- **Response Codes**:
  - `200 OK`: Dependencies operational
  - `503 Service Unavailable`: One or more services are degraded
- **Response Body (JSON)**:
```json
{
  "status": "ok",
  "checks": {
    "database": "ok",
    "redis": "ok"
  }
}
```

---

## 🔌 WebSocket progress streaming (`/ws/tasks/{task_id}/stream`)

Provides real-time event pub/sub connection to monitor active task cycles, terminal logging outputs, and graph updates.

### 1. Connecting
Establish a standard WebSocket connection:
```javascript
const ws = new WebSocket("ws://localhost:8000/api/v1/ws/tasks/9a0a7f14-a957-4187-8df9-14a511ef590e/stream");
```

### 2. Events Stream Payload

#### Node Execution Start
Fires when an agent begins execution.
```json
{
  "event": "agent_started",
  "agent": "planner_agent",
  "timestamp": "2026-07-17T12:00:02.124Z"
}
```

#### Node Execution Completion
Fires when an agent node finishes its step.
```json
{
  "event": "agent_completed",
  "agent": "planner_agent",
  "duration_ms": 2340,
  "timestamp": "2026-07-17T12:00:04.464Z"
}
```

#### Agent Status Message
Relays descriptive status logs for telemetry feeds.
```json
{
  "event": "progress",
  "message": "Retriever found 14 relevant reference chunks in pgvector.",
  "timestamp": "2026-07-17T12:00:10.152Z"
}
```

#### Graph Loop Iteration Guard
Sent if loop guards trigger or nodes skip execution.
```json
{
  "event": "skipped",
  "agent": "web_search_agent",
  "reason": "Internal knowledge base confidence threshold satisfied. Skipping live SERP search.",
  "timestamp": "2026-07-17T12:00:12.355Z"
}
```

#### Error Handler Trigger
Dispatched when exceptions occur during agent processing.
```json
{
  "event": "error",
  "message": "LLM failed to output compliant JSON schema.",
  "timestamp": "2026-07-17T12:00:30.985Z"
}
```

#### Task Finalization
Fires when the report compiles and is saved in PostgreSQL.
```json
{
  "event": "report_ready",
  "task_id": "9a0a7f14-a957-4187-8df9-14a511ef590e",
  "report_url": "/api/v1/reports/9a0a7f14-a957-4187-8df9-14a511ef590e",
  "timestamp": "2026-07-17T12:01:15.112Z"
}
```
