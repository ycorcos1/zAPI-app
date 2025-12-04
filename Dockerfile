# =============================================================================
# Production Dockerfile for zAPI
# Multi-stage build for minimal image size and security
# =============================================================================

# ---------------------
# Stage 1: Builder
# ---------------------
FROM python:3.11-slim AS builder

WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir gunicorn

# ---------------------
# Stage 2: Production
# ---------------------
FROM python:3.11-slim AS production

# Security: run as non-root user
RUN groupadd --gid 1000 zapi \
    && useradd --uid 1000 --gid zapi --shell /bin/bash --create-home zapi

WORKDIR /app

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy application code
COPY --chown=zapi:zapi app/ ./app/
COPY --chown=zapi:zapi migrations/ ./migrations/
COPY --chown=zapi:zapi scripts/ ./scripts/
COPY --chown=zapi:zapi alembic.ini ./

# Switch to non-root user
USER zapi

EXPOSE 8000

# Health check for container orchestration
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# Production server with Gunicorn + Uvicorn workers
CMD ["gunicorn", "app.main:app", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "4", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--access-logfile", "-", \
     "--error-logfile", "-", \
     "--capture-output", \
     "--enable-stdio-inheritance"]
