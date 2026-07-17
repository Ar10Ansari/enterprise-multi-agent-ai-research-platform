# ═══════════════════════════════════════════════════════════════════════
# Stage 1: Builder — installs dependencies, runs no runtime code
# ═══════════════════════════════════════════════════════════════════════
FROM python:3.12-slim AS builder

# Install uv for fast dependency resolution
COPY --from=ghcr.io/astral-sh/uv:0.5.10 /uv /usr/local/bin/uv

WORKDIR /build

# Copy dependency definition first (cache layer)
COPY pyproject.toml ./

# Install all dependencies into /build/.venv
RUN uv venv .venv && \
    uv pip install --no-cache --project . --all-extras

# ═══════════════════════════════════════════════════════════════════════
# Stage 2: Runtime — minimal image with no build tools
# ═══════════════════════════════════════════════════════════════════════
FROM python:3.12-slim AS runtime

# Security hardening: run as non-root user
RUN groupadd --gid 1001 appgroup && \
    useradd --uid 1001 --gid appgroup --no-create-home appuser

WORKDIR /app

# Copy virtualenv from builder (no pip, no uv, no compiler)
COPY --from=builder /build/.venv /app/.venv

# Copy application source
COPY app/ ./app/
COPY migrations/ ./migrations/
COPY alembic.ini ./

# Set PATH to include venv binaries
ENV PATH="/app/.venv/bin:$PATH"

# Runtime environment defaults (override via docker-compose / K8s secrets)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    ENVIRONMENT=production

# Switch to non-root user
USER appuser

# Expose port
EXPOSE 8000

# Health check (uses liveness endpoint)
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/v1/health')" \
    || exit 1

# Start uvicorn with production settings
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--no-access-log"]
