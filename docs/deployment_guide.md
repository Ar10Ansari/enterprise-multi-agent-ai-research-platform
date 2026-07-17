# Deployment Guide — Enterprise Multi-Agent AI Research Platform

This guide outlines the production deployment strategy, environment variables configuration, and containerized layouts for the Multi-Agent AI Research Platform.

---

## 📦 Container Topology

The platform coordinates three key components in its runtime context:

1. **FastAPI Application**: Serves the REST API endpoints and active WebSocket streaming nodes.
2. **PostgreSQL DB + pgvector**: Persists task records, agent audits, final reports, and vectorized long-term memory embeddings.
3. **Redis Cache**: Coordinates pub/sub event routing (WS synchronization) and short-term agent session history cache.

---

## ⚙️ Environment Configuration

Copy the sample configurations and populate production credentials:
```bash
cp backend/.env.example backend/.env
```

### Critical Environment Variables

| Variable | Description | Production Requirement |
| :--- | :--- | :--- |
| `DATABASE_URL` | PostgreSQL connection string | Use asyncpg client driver (`postgresql+asyncpg://user:pass@host:port/dbname`) |
| `REDIS_URL` | Redis connection string | High-availability clustered URL (`redis://:password@host:port/db`) |
| `LITELLM_API_KEY` | LLM Gateway Access Token | Gemini/OpenAI API Credentials |
| `TAVILY_API_KEY` | Live Web Search Access Token | Tavily Search Token |
| `ALLOWED_ORIGINS` | CORS allowed hosts list | Set explicitly to your production web app domain (no wildcards) |
| `LOG_LEVEL` | Application logging granularity | Set to `INFO` or `WARN` (structured JSON logging is active automatically) |

---

## 🚀 Docker Compose Production Configuration

In a production scenario, use standard Docker Compose patterns to mount volume caches and scale application nodes.

### Docker Compose Manifest (`docker-compose.yml`)

```yaml
version: '3.8'

services:
  postgres:
    image: pgvector/pgvector:pg16
    container_name: research_postgres
    restart: always
    environment:
      POSTGRES_USER: ${POSTGRES_USER:-postgres}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-postgres_secure_pass}
      POSTGRES_DB: ${POSTGRES_DB:-research_db}
    ports:
      - "5432:5432"
    volumes:
      - postgres_prod_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    container_name: research_redis
    restart: always
    command: redis-server --requirepass ${REDIS_PASSWORD:-redis_secure_pass}
    ports:
      - "6379:6379"
    volumes:
      - redis_prod_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "-a", "${REDIS_PASSWORD}", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: research_backend
    restart: always
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    environment:
      - DATABASE_URL=postgresql+asyncpg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@postgres:5432/${POSTGRES_DB}
      - REDIS_URL=redis://:${REDIS_PASSWORD}@redis:6379/0
      - LITELLM_API_KEY=${LITELLM_API_KEY}
      - TAVILY_API_KEY=${TAVILY_API_KEY}
      - ENVIRONMENT=production
    ports:
      - "8000:8000"
    healthcheck:
      test: ["CMD", "wget", "--no-verbose", "--tries=1", "--spider", "http://localhost:8000/api/v1/health"]
      interval: 15s
      timeout: 5s
      retries: 3

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    container_name: research_frontend
    restart: always
    ports:
      - "80:80"
    depends_on:
      - backend

volumes:
  postgres_prod_data:
  redis_prod_data:
```

---

## 🛠️ DB Migrations Setup

Ensure database migrations are applied before starting the service. 

1. **Alembic Configuration**: Configure database URLs in `alembic.ini` or verify the env script reads `DATABASE_URL` dynamically.
2. **Apply Migrations**:
   ```bash
   docker-compose exec backend alembic upgrade head
   ```

---

## 🔒 Security Hardening

To prepare this system for an enterprise-level checklist, verify the following configurations:

1. **CORS Configuration**: Open `app/main.py` and enforce that `allow_origins` reads directly from the validated environment configuration (`settings.allowed_origins`) instead of mapping wildcard `*` domains in production.
2. **Secrets Protection**: Avoid writing LLM secrets, DB passwords, or search keys to environment log files. The application's `structlog` filters out sensitive keyword parameters.
3. **Database Security**: Enforce TLS connections to your hosted database instances.
4. **WebSocket Rate Limits**: In production gateways (e.g., Nginx, Traefik), configure connection tracking limits to protect WebSocket endpoints from distributed denial-of-service (DDoS) loops.
